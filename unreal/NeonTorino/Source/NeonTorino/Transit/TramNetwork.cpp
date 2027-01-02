#include "TramNetwork.h"

#include "GttTram.h"
#include "Player/OnFootPlayer.h"
#include "Dom/JsonObject.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogNeonTrams, Log, All);

namespace
{
	constexpr double RailSquare = 1000.0; // cm
	constexpr double GaugeCm = 143.5;       // standard gauge, Turin
	constexpr double StopSearchCm = 1500.0; // a platform belongs to a route if it is this close to its track
	constexpr double StopMergeCm = 3000.0;  // platforms of both directions project to nearly the same point
}

ATramNetwork::ATramNetwork()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	Rails = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Rails"));
	Rails->SetupAttachment(Root);
	Rails->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rails->SetCastShadow(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Rails->SetStaticMesh(Cube.Object);
	}
}

void ATramNetwork::BeginPlay()
{
	Super::BeginPlay();
	if (!Data.Load(GetWorld(), DataFile, AxisMode))
	{
		return;
	}
	BuildRails();
	BuildRoutes();
	SpawnTrams();
}

void ATramNetwork::BuildRails()
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (Base)
	{
		UMaterialInstanceDynamic* Steel = UMaterialInstanceDynamic::Create(Base, this);
		Steel->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.32f, 0.31f, 0.30f));
		Rails->SetMaterial(0, Steel);
	}

	int32 Count = 0;
	for (const TSharedPtr<FJsonValue>& T : Data.Array(TEXT("tramTracks")))
	{
		const TArray<FVector2D> P = FSantaRitaData::ReadPolyline(T);
		for (int32 i = 0; i + 1 < P.Num(); ++i)
		{
			const FVector A = ToWorld(P[i].X, P[i].Y);
			const FVector B = ToWorld(P[i + 1].X, P[i + 1].Y);
			const FVector D = B - A;
			const double Len = D.Size2D();
			if (Len < 1.0)
			{
				continue;
			}
			const FVector Dir = D / Len;
			const FVector Side(-Dir.Y, Dir.X, 0.0);
			const FRotator Rot = Dir.Rotation();
			for (const double Offset : {-GaugeCm / 2, GaugeCm / 2})
			{
				// a cube is 100 cm: rails 7 cm wide, 8 cm tall, a little longer than the segment so bends have no gaps
				const FVector Mid = (A + B) / 2 + Side * Offset + FVector(0, 0, RailHeight - 4.0);
				Rails->AddInstance(FTransform(Rot, Mid, FVector((Len + 20.0) / 100.0, 0.07, 0.08)), true);
				++Count;
				// pieces shorter than a square, each in the square of its middle
				const FVector2D From(A + Side * Offset), Step = FVector2D(Dir) * Len / FMath::CeilToDouble(Len / RailSquare);
				for (int32 k = 0; k < FMath::CeilToInt(Len / RailSquare); ++k)
				{
					const FVector2D P0 = From + Step * k, M = P0 + Step / 2;
					RailMap.FindOrAdd(FIntPoint(FMath::FloorToInt(M.X / RailSquare), FMath::FloorToInt(M.Y / RailSquare))).Emplace(P0, P0 + Step);
				}
			}
		}
	}
	UE_LOG(LogNeonTrams, Log, TEXT("Trams: %d rail pieces"), Count);
}

bool ATramNetwork::CrossesRail(const FVector2D& Was, const FVector2D& Now, bool& bOn, FVector2D& Along) const
{
	bOn = false;
	bool bOver = false;
	const FIntPoint Mid(FMath::FloorToInt(Now.X / RailSquare), FMath::FloorToInt(Now.Y / RailSquare));
	for (int32 dx = -1; dx <= 1; ++dx)
	{
		for (int32 dy = -1; dy <= 1; ++dy)
		{
			const TArray<TPair<FVector2D, FVector2D>>* Here = RailMap.Find(Mid + FIntPoint(dx, dy));
			for (int32 k = 0; Here && k < Here->Num(); ++k)
			{
				const FVector2D A = (*Here)[k].Key, B = (*Here)[k].Value, Dir = (B - A).GetSafeNormal();
				const double S0 = FVector2D::CrossProduct(Dir, Was - A), S1 = FVector2D::CrossProduct(Dir, Now - A), T = FVector2D::DotProduct(Now - A, Dir);
				if (T < 0.0 || T > FVector2D::Distance(A, B))
				{
					continue;
				}
				bOver |= S0 * S1 < 0.0;
				if (FMath::Abs(S1) < 9.0) // half a tyre
				{
					bOn = true;
					Along = Dir;
				}
			}
		}
	}
	return bOver;
}

void ATramNetwork::BuildRoutes()
{
	TArray<FVector> StopPoints;
	TArray<FString> Names;
	for (const TSharedPtr<FJsonValue>& S : Data.Array(TEXT("tramStops")))
	{
		double E, N;
		if (FSantaRitaData::ReadPosition(S->AsObject(), E, N))
		{
			StopPoints.Add(ToWorld(E, N, RailHeight / 100.0));
			S->AsObject()->TryGetStringField(TEXT("name"), Names.AddDefaulted_GetRef());
		}
	}

	for (const TSharedPtr<FJsonValue>& L : Data.Array(TEXT("tramLines")))
	{
		const TSharedPtr<FJsonObject>* Obj = nullptr;
		if (!L->TryGetObject(Obj))
		{
			continue;
		}
		FTramLineRoute Route;
		if (!(*Obj)->TryGetStringField(TEXT("line"), Route.Line))
		{
			double Num = 0;
			Route.Line = (*Obj)->TryGetNumberField(TEXT("line"), Num) ? FString::FromInt(int32(Num)) : TEXT("?");
		}
		const TSharedPtr<FJsonValue> PointsValue = (*Obj)->TryGetField(TEXT("points"));
		const TArray<FVector2D> P = FSantaRitaData::ReadPolyline(PointsValue);
		if (P.Num() < 2)
		{
			continue;
		}

		USplineComponent* Spline = NewObject<USplineComponent>(this);
		Spline->SetupAttachment(Root);
		Spline->RegisterComponent();
		Spline->ClearSplinePoints(false);
		for (int32 i = 0; i < P.Num(); ++i)
		{
			Spline->AddSplinePoint(ToWorld(P[i].X, P[i].Y, RailHeight / 100.0), ESplineCoordinateSpace::World, false);
			Spline->SetSplinePointType(i, ESplinePointType::Linear, false);
		}
		Spline->UpdateSpline();
		Route.Path = Spline;

		// stops: platforms close to this track, projected onto it; both directions' platforms are merged
		TArray<TPair<float, FString>> Found;
		for (int32 i = 0; i < StopPoints.Num(); ++i)
		{
			const FVector& Stop = StopPoints[i];
			const float Key = Spline->FindInputKeyClosestToWorldLocation(Stop);
			const FVector OnTrack = Spline->GetLocationAtSplineInputKey(Key, ESplineCoordinateSpace::World);
			if (FVector::Dist2D(OnTrack, Stop) > StopSearchCm)
			{
				continue;
			}
			const float D = Spline->GetDistanceAlongSplineAtSplineInputKey(Key);
			if (!Found.ContainsByPredicate([D](const TPair<float, FString>& Other) { return FMath::Abs(Other.Key - D) < StopMergeCm; }))
			{
				Found.Emplace(D, Names[i]);
			}
		}
		Found.Sort([](const TPair<float, FString>& A, const TPair<float, FString>& B) { return A.Key < B.Key; });
		for (const TPair<float, FString>& Stop : Found)
		{
			Route.Stops.Add(Stop.Key);
			Route.StopNames.Add(Stop.Value);
		}
		UE_LOG(LogNeonTrams, Log, TEXT("Trams: line %s, %.0f m, %d stops"), *Route.Line, Spline->GetSplineLength() / 100.0, Route.Stops.Num());
		Routes.Add(Route);
	}
}

void ATramNetwork::SpawnTrams()
{
	for (int32 r = 0; r < Routes.Num(); ++r)
	{
		const FTramLineRoute& Route = Routes[r];
		const float Length = Route.Path->GetSplineLength();
		for (int32 k = 0; k < TramsPerRoute; ++k)
		{
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AGttTram* Tram = GetWorld()->SpawnActor<AGttTram>(AGttTram::StaticClass(), FTransform::Identity, Params);
			if (Tram)
			{
				// spread the trams along the line
				const float Start = Length * (k + 0.5f) / FMath::Max(1, TramsPerRoute);
				Tram->Setup(Route.Path, Route.Stops, Route.StopNames, Route.Line, Start);
				Trams.Add(Tram);
			}
		}
	}
	UE_LOG(LogNeonTrams, Log, TEXT("Trams: %d trams on %d routes"), Trams.Num(), Routes.Num());
}

FVector ATramNetwork::FindOpenDoor(const FVector& Near) const
{
	FVector Best = FVector::ZeroVector;
	for (const AGttTram* Tram : Trams)
	{
		const FVector Door = Tram ? Tram->FindOpenDoor(Near) : FVector::ZeroVector;
		if (!Door.IsZero() && (Best.IsZero() || FVector::DistSquared(Door, Near) < FVector::DistSquared(Best, Near)))
		{
			Best = Door;
		}
	}
	return Best;
}

bool ATramNetwork::OpenDoor(const FVector& Near, FVector& At, FVector& In) const
{
	double Least = 1e12;
	for (const AGttTram* Tram : Trams)
	{
		FVector Door, Way;
		if (Tram && Tram->OpenDoor(Near, Door, Way) && FVector::DistSquared2D(Door, Near) < Least)
		{
			Least = FVector::DistSquared2D(Door, Near);
			At = Door;
			In = Way;
		}
	}
	return Least < 1e12;
}

bool ATramNetwork::Board(AOnFootPlayer* Person)
{
	return Trams.ContainsByPredicate([Person](AGttTram* Tram) { return Tram && Tram->Board(Person); });
}

bool ATramNetwork::Alight(AOnFootPlayer* Person)
{
	return Trams.ContainsByPredicate([Person](AGttTram* Tram) { return Tram && Tram->Alight(Person); });
}

FString ATramNetwork::GetWords(bool bItalian) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (const AOnFootPlayer* Person = Controller ? Cast<AOnFootPlayer>(Controller->GetPawn()) : nullptr)
	{
		for (const AGttTram* Tram : Trams)
		{
			if (const FString Words = Tram ? Tram->GetWords(*Person, bItalian) : FString(); !Words.IsEmpty())
			{
				return Words;
			}
		}
	}
	return FString();
}
