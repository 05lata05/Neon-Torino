// Deliveries: the first reason to drive around. A yellow marker waits on a street near the player; driving or walking
// into it starts a delivery to another street, with a time limit; arriving in time pays. The money is kept between games.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand. The marker, the
// time and the money are drawn by Player/StreetHud.
//
// Real data: the streets and their names (OpenStreetMap road graph). Invented details: everything else. The places are
// points of streets, not shops: no real business is involved (docs/REALISM.md). Reward and time follow the browser
// game's rule (MISSIONS.delivery in src/config.js): a base plus an amount per metre, distance over a speed plus a margin.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "DeliverySystem.generated.h"

class UStaticMeshComponent;

UCLASS()
class UNeonTorinoSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	int32 Money = 0;

	UPROPERTY()
	int32 Deliveries = 0;
};

UCLASS()
class ADeliverySystem : public AActor
{
	GENERATED_BODY()

public:
	ADeliverySystem();

	virtual void Tick(float DeltaSeconds) override;

	// a fine: never below zero
	void Pay(int32 Euros);

	// for the HUD
	bool IsUnderWay() const { return bUnderWay; }
	bool HasMarker() const { return bMarker; }
	FVector2D GetMarker() const { return Marker; }
	const FString& GetStreet() const { return Street; }
	float GetTimeLeft() const { return TimeLeft; }
	int32 GetReward() const { return Reward; }
	int32 GetMoney() const { return Money; }
	// result of the last delivery, shown for a few seconds: 0 none, 1 paid, -1 too late
	int32 GetLastResult() const { return ResultTime > 0.f ? LastResult : 0; }

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Deliveries")
	float MarkerRadius = 450.f; // cm

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Deliveries")
	int32 RewardBase = 40; // euros

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Deliveries")
	float RewardPerMetre = 0.12f;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Deliveries")
	float ExpectedSpeed = 6.5f; // m/s as the crow flies, for the time limit

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Deliveries")
	float TimeMargin = 25.f; // seconds

protected:
	virtual void BeginPlay() override;

private:
	struct FPlace
	{
		FVector2D P;
		FString Street;
	};

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Beam;

	TArray<FPlace> Places;
	FRandomStream Random;
	bool bUnderWay = false, bMarker = false;
	FVector2D Marker = FVector2D::ZeroVector;
	FString Street;
	float TimeLeft = 0.f, ResultTime = 0.f, Pause = 3.f;
	int32 Reward = 0, Money = 0, Deliveries = 0, LastResult = 0;

	// a place between Min and Max cm from P; false if there is none
	bool Choose(const FVector2D& P, double Min, double Max);
	void Save() const;
};
