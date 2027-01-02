#include "CityTrafficParts.h"

#include "NeonTorinoPlayerController.h"
#include "CarModels.h"
#include "GttTram.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr float LightCycle = 34.f, LightGreen = 14.f; // seconds
}

void ACityTraffic::ReadZebras(const FCityData& Data, const FCityData& Scatter)
{
	if (!Scatter.Root)
	{
		return;
	}
	for (const TSharedPtr<FJsonValue>& V : Scatter.Array(TEXT("zebras")))
	{
		const TArray<TSharedPtr<FJsonValue>>& Row = V->AsArray();
		FZebra& Zebra = Zebras.AddDefaulted_GetRef(); // one for each row: the numbers are those of the file
		if (Row.Num() < 4)
		{
			continue;
		}
		const double E = Row[0]->AsNumber(), S = Row[1]->AsNumber(), Angle = FMath::DegreesToRadians(Row[2]->AsNumber());
		const FVector At = Data.ToWorld(E, S);
		Zebra.P = FVector2D(At);
		Zebra.Dir = FVector2D(Data.ToWorld(E + FMath::Cos(Angle), S + FMath::Sin(Angle)) - At).GetSafeNormal();
		Zebra.Half = float(Row[3]->AsNumber()) * 50.f;
		double Nearest = 3000.0;
		for (FEdge& Edge : Edges)
		{
			const FVector2D To = Zebra.P - Edge.A;
			const double Along = FVector2D::DotProduct(To, Edge.Dir), Aside = FMath::Abs(To.X * Edge.Dir.Y - To.Y * Edge.Dir.X);
			if (Aside > 250.0 || Along < 0.0 || Along > Edge.Length || FMath::Abs(FVector2D::DotProduct(Edge.Dir, Zebra.Dir)) < 0.85)
			{
				continue;
			}
			Edge.Zebras.Emplace(float(Along), Zebras.Num() - 1);
			for (const TPair<int32, double>& End : {TPair<int32, double>(Edge.To, Edge.Length - Along), TPair<int32, double>(Edge.From, Along)})
			{
				if (Nodes[End.Key].bLights && End.Value < Nearest)
				{
					Nearest = End.Value;
					Zebra.Node = End.Key;
				}
			}
		}
	}
	int32 Crossed = 0;
	for (FEdge& Edge : Edges)
	{
		Edge.Zebras.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
		Crossed += !Edge.Zebras.IsEmpty();
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d zebras on %d edges"), Zebras.Num(), Crossed);
}

void ACityTraffic::Claim(int32 Zebra)
{
	if (Zebras.IsValidIndex(Zebra))
	{
		Zebras[Zebra].ClaimedAt = float(GetWorld()->GetTimeSeconds());
	}
}

bool ACityTraffic::MayCross(int32 Index, float Seconds)
{
	if (!Zebras.IsValidIndex(Index))
	{
		return false;
	}
	const FZebra& Zebra = Zebras[Index];
	if (Zebra.Node != INDEX_NONE && RedFor(Nodes[Zebra.Node], Zebra.Dir) < Seconds)
	{
		return false; // the cars have the green, or soon will
	}
	Claim(Index);
	auto Comes = [&Zebra](const FVector2D& P, const FVector2D& Dir, float Speed, float Front, float Back)
	{
		const FVector2D To = Zebra.P - P;
		const double Ahead = FVector2D::DotProduct(To, Dir), Aside = FMath::Abs(To.X * Dir.Y - To.Y * Dir.X);
		return Aside < Zebra.Half + 150.0 && Ahead > -Back - 170.0 && Ahead - Front < (Speed > 40.f ? 220.0 + Speed * 1.8 : 130.0);
	};
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			const float Half = CarModels::Get(Car.Model).HalfLength;
			if (Comes(Car.Middle, Car.Heading, Car.Speed, Half, Half))
			{
				return false;
			}
		}
	}
	for (TActorIterator<AGttTram> Tram(GetWorld()); Tram; ++Tram)
	{
		if (Tram->Comes(Zebra.P, Zebra.Half))
		{
			return false;
		}
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr)
	{
		const FVector2D V(Pawn->GetVelocity());
		return V.Size() < 250.0 || !Comes(FVector2D(Pawn->GetActorLocation()), V.GetSafeNormal(), float(V.Size()), 250.f, 250.f);
	}
	return true;
}

void ACityTraffic::MakeSignals()
{
	auto Make = [this](const TCHAR* Material)
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCullDistances(12000, 15000);
		if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, Material))
		{
			C->SetMaterial(0, Paint);
		}
		C->RegisterComponent();
		return C;
	};
	GreenLamps = Make(TEXT("/Game/Art/Materials/MI_Light_Green.MI_Light_Green"));
	RedLamps = Make(TEXT("/Game/Art/Materials/MI_Light_Red.MI_Light_Red"));
	for (const FSignal& Signal : Signals)
	{
		const FTransform Hidden(Signal.Face, Signal.At, FVector(0.001f));
		GreenLamps->AddInstance(Hidden, true);
		RedLamps->AddInstance(Hidden, true);
	}
}

void ACityTraffic::UpdateSignals(float Dt)
{
	NextSignals -= Dt;
	if (NextSignals > 0.f)
	{
		return;
	}
	NextSignals = 0.25f;
	bool bChanged = false;
	for (int32 i = 0; i < Signals.Num(); ++i)
	{
		FSignal& Signal = Signals[i];
		const FVector Front = Signal.Face.Vector();
		// the cars that see it drive the other way
		const int32 State = Signal.Node != INDEX_NONE && RedLight(Nodes[Signal.Node], FVector2D(-Front.X, -Front.Y)) ? 1 : 0;
		if (State == Signal.State)
		{
			continue;
		}
		Signal.State = State;
		bChanged = true;
		// a disc 21 cm wide in front of the lamp of the model (art/ASSETS.md): the basic cylinder is 1 m wide and tall, lying down
		const FRotator Lying(90.f, Signal.Face.Yaw, 0.f);
		const FVector Shown(0.2f, 0.2f, 0.01f), Hidden(0.001f);
		GreenLamps->UpdateInstanceTransform(i, FTransform(Lying, Signal.At + Front * 29.8f + FVector(0.f, 0.f, 248.9f), State ? Hidden : Shown), true, false, true);
		RedLamps->UpdateInstanceTransform(i, FTransform(Lying, Signal.At + Front * 29.8f + FVector(0.f, 0.f, 304.3f), State ? Shown : Hidden), true, false, true);
	}
	if (bChanged)
	{
		GreenLamps->MarkRenderStateDirty();
		RedLamps->MarkRenderStateDirty();
	}
}

bool ACityTraffic::RedLight(const FNode& Node, const FVector2D& Dir) const
{
	return RedFor(Node, Dir) > 0.f;
}

float ACityTraffic::RedFor(const FNode& Node, const FVector2D& Dir) const
{
	if (!Node.bLights)
	{
		return 0.f;
	}
	const bool bFirst = FMath::Abs(FVector2D::DotProduct(Dir, Node.Axis)) > 0.7;
	const float T = FMath::Fmod(float(GetWorld()->GetTimeSeconds()) + float(Node.Group * 7 % 34), LightCycle);
	const float Mine = bFirst ? T : FMath::Fmod(T + LightCycle / 2, LightCycle);
	return Mine > LightGreen ? LightCycle - Mine : 0.f;
}
