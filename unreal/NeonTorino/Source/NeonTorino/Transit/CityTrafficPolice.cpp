#include "CityTrafficParts.h"

#include "NeonTorinoPlayerController.h"
#include "City/ShopInteriors.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Player/DeliverySystem.h"

namespace
{
	// the browser game's numbers (POLICE in src/config.js)
	constexpr float LoseBase = 7.f, LosePerLevel = 2.5f, BustSeconds = 1.5f;
	constexpr int32 FineBase = 200, FinePerLevel = 150;
}

using namespace CityTrafficParts;

int32 ACityTraffic::ChooseChase(int32 Index) const
{
	const FEdge& Edge = Edges[Index];
	int32 Best = INDEX_NONE;
	float BestWay = 1e9f;
	for (int32 Out : Nodes[Edge.To].Out)
	{
		// turning round costs 60 m, so that they do not dither
		const float Length = Edges[Out].Length + (Way.IsValidIndex(Edges[Out].To) ? Way[Edges[Out].To] : 0.f) + (Edges[Out].To == Edge.From ? 6000.f : 0.f);
		if (Length < BestWay)
		{
			BestWay = Length;
			Best = Out;
		}
	}
	return Best;
}

int32 ACityTraffic::PoliceWanted() const
{
	return PoliceCars[FMath::Clamp(Wanted, 0, 5)];
}

void ACityTraffic::AddHeat(int32 Level)
{
	if (HeatPause > 0.f)
	{
		return; // one crash is one crash, however many blows it takes
	}
	HeatPause = 2.f;
	Unseen = 0.f;
	Wanted = FMath::Min(5, Wanted < Level ? Level : Wanted + 1);
}

void ACityTraffic::UpdatePolice(float Dt, const APawn* Pawn)
{
	HeatPause = FMath::Max(0.f, HeatPause - Dt);
	FineTime = FMath::Max(0.f, FineTime - Dt);
	if (Wanted == 0 || !Pawn)
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	const FVector2D Player(At.X, At.Y);

	// twice a second: the way to the player from every junction
	NextWays -= Dt;
	if (NextWays <= 0.f)
	{
		NextWays = 0.5f;
		int32 Nearest = 0;
		for (int32 i = 1; i < Nodes.Num(); ++i)
		{
			if (FVector2D::DistSquared(Nodes[i].P, Player) < FVector2D::DistSquared(Nodes[Nearest].P, Player))
			{
				Nearest = i;
			}
		}
		FindWays(Nearest);
	}

	double Closest = 1e9;
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.bPolice && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			Closest = FMath::Min(Closest, FVector2D::Distance(Car.P, Player));
		}
	}
	FromAbove = FMath::Max(0.f, FromAbove - Dt);
	Unseen = Closest < 7000.0 || FromAbove > 0.f ? 0.f : Unseen + Dt;
	if (Unseen > LoseBase + LosePerLevel * Wanted + 10.f) // 10 s more than in the browser game: the cars start farther away
	{
		Wanted = 0;
		return;
	}
	NearestPolice = float(Closest);
	// from behind the queue that forms at a stopped car they come on foot: it takes longer
	Caught = Closest < 1900.0 && Pawn->GetVelocity().Size() < 150.0 ? Caught + (Closest < 750.0 ? Dt : Dt * 0.35f) : 0.f;
	if (Caught > BustSeconds)
	{
		Fine = FineBase + FinePerLevel * Wanted;
		FineTime = 5.f;
		Caught = 0.f;
		Wanted = 0;
		HeatPause = 5.f;
		if (ADeliverySystem* const It = FindSystem<ADeliverySystem>(GetWorld()))
		{
			It->Arrested(Fine);
		}
		// to the nearest station, and out again
		TakenTo.Reset();
		FVector Room, Facing;
		if (AShopInteriors* const Shops = FindSystem<AShopInteriors>(GetWorld()))
		{
			TakenTo = Shops->FindService(TEXT("police"), Pawn->GetActorLocation(), Room, Facing);
		}
		if (ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(Pawn->GetController()); Mind && !TakenTo.IsEmpty())
		{
			Mind->TakenAway(Room, Facing);
		}
	}
}

bool ACityTraffic::GetNearestPolice(const FVector& From, FVector& Out) const
{
	double Best = MAX_dbl;
	for (const FTrafficCar& Car : Cars)
	{
		if (Wanted > 0 && Car.bPolice && Car.Body && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			const FVector At = Car.Body->GetComponentLocation();
			if (const double D = FVector::DistSquared(At, From); D < Best)
			{
				Best = D;
				Out = At;
			}
		}
	}
	return Best < MAX_dbl;
}

void ACityTraffic::GetPoliceCars(const FVector& From, int32 Most, TArray<FTransform>& Out) const
{
	Out.Reset();
	for (const FTrafficCar& Car : Cars)
	{
		if (Wanted > 0 && Car.bPolice && Car.Body && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			Out.Emplace(Car.Body->GetComponentRotation(), Car.Body->GetComponentLocation());
		}
	}
	Out.Sort([&From](const FTransform& A, const FTransform& B) { return FVector::DistSquared(A.GetLocation(), From) < FVector::DistSquared(B.GetLocation(), From); });
	Out.SetNum(FMath::Min(Out.Num(), Most));
}
