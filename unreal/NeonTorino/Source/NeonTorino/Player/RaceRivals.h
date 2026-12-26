// The other cars of a street race (Player/DeliverySystem): three drivers who follow the same way through the gates. Each
// has its own average speed, slows down for the bends, goes round what stands in front, and drives a little harder when
// the player is ahead, a little less when the player is far behind.
//
// Models: SM_Car_*_Body and SM_Car_Wheel of art/ASSETS.md (A6). Invented details: the drivers and how they drive.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RaceRivals.generated.h"

class UStaticMeshComponent;

USTRUCT()
struct FRaceRival
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body = nullptr;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels; // front left, front right, rear left, rear right

	int32 Model = 0;
	float Pace = 1.f;               // times the speed of the line
	float S = 0.f, Speed = 0.f;     // cm along the line, cm/s
	float Side = 0.f, Wanted = 0.f; // cm to the right of the line, and where it is going
	float Free = 1e9f, NextLook = 0.f, Blocked = 0.f, Spin = 0.f;
};

UCLASS()
class ARaceRivals : public AActor
{
	GENERATED_BODY()

public:
	ARaceRivals();

	static constexpr int32 Num = 3;

	// Way: the middle of the road from the start through every gate to the finish. Seconds: how long each takes
	void Begin(const TArray<FVector2D>& Way, const float (&Seconds)[Num]);
	void Finish() { bGone = true; } // they drive on and leave the scene

	virtual void Tick(float DeltaSeconds) override;

	// how far the player is, cm from the finish by road
	void SetPlayerLeft(float Left) { PlayerS = Length - Left; }
	int32 GetAhead() const; // how many are in front of the player
	const TArray<FRaceRival>& GetAll() const { return Rivals; }

private:
	static constexpr float Step = 300.f; // cm between two points of the line

	UPROPERTY()
	TArray<FRaceRival> Rivals;

	TArray<FVector2D> Line;
	TArray<float> Fast; // cm/s at each point
	float Length = 0.f, PlayerS = 0.f, Age = 0.f, GoneFor = 0.f;
	bool bGone = false;

	void At(float S, FVector2D& P, FVector2D& Dir) const;
	void Look(FRaceRival& Car, const FVector2D& P, const FVector2D& Dir);
};
