#include "CityData.h"

#include "Containers/Ticker.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityData, Log, All);

namespace
{
	// every actor of the city reads the same few files when the level starts: each is parsed once, and let go a little later
	TMap<FString, TSharedPtr<FJsonObject>> Parsed;
	FTSTicker::FDelegateHandle Forget;

	constexpr double GroundMarginM = 80.0; // tools/export_gltf.mjs: the ground covers every road + 80 m
	const TArray<TSharedPtr<FJsonValue>> EmptyArray;
}

bool FCityData::IsCity(const UWorld* World)
{
	return World && World->GetMapName().Contains(TEXT("SantaRita"));
}

bool FCityData::Load(UWorld* World, const FString& RelativeFile, int32 ForcedAxis)
{
	FString Path = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), RelativeFile));
	if (!FPaths::FileExists(Path))
	{
		// in the packaged game (package.bat) the files travel inside the project's content
		Path = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("ImportData"), FPaths::GetCleanFilename(RelativeFile));
	}
	check(IsInGameThread());
	if (const TSharedPtr<FJsonObject>* Known = Parsed.Find(Path))
	{
		Root = *Known;
		FindAxes(World, ForcedAxis);
		return true;
	}
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		UE_LOG(LogCityData, Warning, TEXT("City data not found: %s (run npm run unreal)"), *Path);
		return false;
	}
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		UE_LOG(LogCityData, Warning, TEXT("Cannot read %s"), *Path);
		return false;
	}
	Parsed.Add(Path, Root);
	if (!Forget.IsValid())
	{
		Forget = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float) {
			Parsed.Empty();
			Forget.Reset();
			return false;
		}), 20.f);
	}
	FindAxes(World, ForcedAxis);
	return true;
}

void FCityData::FindAxes(UWorld* World, int32 ForcedAxis)
{
	if (ForcedAxis >= 0)
	{
		AxisMode = FMath::Clamp(ForcedAxis, 0, 7);
	}
	else
	{
		ChooseAxisMode(World);
	}
}

FVector FCityData::ToWorld(double East, double South, double Up) const
{
	const bool bSwap = (AxisMode & 4) != 0;
	const double SignX = (AxisMode & 1) ? -1.0 : 1.0;
	const double SignY = (AxisMode & 2) ? -1.0 : 1.0;
	const double A = bSwap ? South : East;
	const double B = bSwap ? East : South;
	return FVector(SignX * A * 100.0, SignY * B * 100.0, Up * 100.0);
}

bool FCityData::ReadPoint(const TSharedPtr<FJsonValue>& Value, double& OutA, double& OutB)
{
	if (!Value.IsValid() || Value->Type != EJson::Array)
	{
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>& P = Value->AsArray();
	if (P.Num() < 2)
	{
		return false;
	}
	OutA = P[0]->AsNumber();
	OutB = P[1]->AsNumber();
	return true;
}

bool FCityData::ReadPosition(const TSharedPtr<FJsonObject>& Object, double& OutEast, double& OutSouth)
{
	return Object.IsValid() && ReadPoint(Object->TryGetField(TEXT("position")), OutEast, OutSouth);
}

TArray<FVector2D> FCityData::ReadPolyline(const TSharedPtr<FJsonValue>& Value)
{
	TArray<FVector2D> Out;
	if (Value.IsValid() && Value->Type == EJson::Array)
	{
		for (const TSharedPtr<FJsonValue>& P : Value->AsArray())
		{
			double A, B;
			if (ReadPoint(P, A, B))
			{
				Out.Emplace(A, B);
			}
		}
	}
	return Out;
}

const TArray<TSharedPtr<FJsonValue>>& FCityData::Array(const TCHAR* Field, const TCHAR* Child) const
{
	if (!Root.IsValid())
	{
		return EmptyArray;
	}
	const TArray<TSharedPtr<FJsonValue>>* Out = nullptr;
	if (Child)
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		if (Root->TryGetObjectField(Field, Object) && (*Object)->TryGetArrayField(Child, Out))
		{
			return *Out;
		}
		return EmptyArray;
	}
	return Root->TryGetArrayField(Field, Out) ? *Out : EmptyArray;
}

bool FCityData::StreetNear(double East, double South, double MinLength, FVector2D& OutPlace, float& OutYaw, FString& OutName) const
{
	const TArray<TSharedPtr<FJsonValue>>& Nodes = Array(TEXT("roadGraph"), TEXT("nodes"));
	const TArray<TSharedPtr<FJsonValue>>& Streets = Array(TEXT("roadGraph"), TEXT("streets"));
	const FVector2D Wanted(ToWorld(East, South));
	double Least = TNumericLimits<double>::Max();
	for (const TSharedPtr<FJsonValue>& V : Array(TEXT("roadGraph"), TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		if (E.Num() < 3 || !Nodes.IsValidIndex(int32(E[0]->AsNumber())) || !Nodes.IsValidIndex(int32(E[1]->AsNumber())) || !Streets.IsValidIndex(int32(E[2]->AsNumber())))
		{
			continue;
		}
		double E0, S0, E1, S1;
		if (!ReadPoint(Nodes[int32(E[0]->AsNumber())], E0, S0) || !ReadPoint(Nodes[int32(E[1]->AsNumber())], E1, S1))
		{
			continue;
		}
		const FVector2D A(ToWorld(E0, S0)), B(ToWorld(E1, S1)), Middle = (A + B) / 2;
		const double D = FVector2D::Distance(Middle, Wanted);
		const TSharedPtr<FJsonObject> Object = Streets[int32(E[2]->AsNumber())]->AsObject();
		FString Name;
		if (D < Least && FVector2D::Distance(A, B) >= MinLength * 100.0 && Object.IsValid() && Object->TryGetStringField(TEXT("name"), Name) && !Name.IsEmpty())
		{
			Least = D;
			OutPlace = Middle;
			OutYaw = FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X));
			OutName = Name;
		}
	}
	return Least < TNumericLimits<double>::Max();
}

void FCityData::ChooseAxisMode(UWorld* World)
{
	AxisMode = 0;
	double E0 = TNumericLimits<double>::Max(), E1 = TNumericLimits<double>::Lowest();
	double S0 = E0, S1 = E1;
	for (const TSharedPtr<FJsonValue>& N : Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E, S;
		if (ReadPoint(N, E, S))
		{
			E0 = FMath::Min(E0, E);
			E1 = FMath::Max(E1, E);
			S0 = FMath::Min(S0, S);
			S1 = FMath::Max(S1, S);
		}
	}
	FBox Ground(ForceInit);
	if (World)
	{
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			const UStaticMeshComponent* C = It->GetStaticMeshComponent();
			if (C && C->GetStaticMesh() && C->GetStaticMesh()->GetName().Contains(TEXT("Ground")))
			{
				Ground += It->GetComponentsBoundingBox(true);
			}
		}
	}
	if (!Ground.IsValid || E0 > E1)
	{
		UE_LOG(LogCityData, Warning, TEXT("No imported Ground mesh found: axis mode 0 (props may be off the streets)"));
		return;
	}
	E0 -= GroundMarginM;
	E1 += GroundMarginM;
	S0 -= GroundMarginM;
	S1 += GroundMarginM;
	double BestError = TNumericLimits<double>::Max();
	int32 BestMode = 0;
	for (int32 Mode = 0; Mode < 8; ++Mode)
	{
		AxisMode = Mode;
		FBox Box(ForceInit);
		Box += ToWorld(E0, S0);
		Box += ToWorld(E1, S1);
		const double Error = FMath::Abs(Box.Min.X - Ground.Min.X) + FMath::Abs(Box.Max.X - Ground.Max.X) +
			FMath::Abs(Box.Min.Y - Ground.Min.Y) + FMath::Abs(Box.Max.Y - Ground.Max.Y);
		if (Error < BestError)
		{
			BestError = Error;
			BestMode = Mode;
		}
	}
	AxisMode = BestMode;
	UE_LOG(LogCityData, Log, TEXT("City data: axis mode %d, ground match within %.1f m"), AxisMode, BestError / 400.0);
}
