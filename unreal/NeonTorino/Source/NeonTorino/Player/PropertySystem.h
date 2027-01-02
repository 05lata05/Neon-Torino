// Something to spend the money on: eight small businesses to buy, which then earn while the game is played. Each is a ring of
// light on a street, blue while for sale, gold once it is the player's: B buys it, passing over it empties the till.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem.
//
// Real data: the streets the rings lie on (OpenStreetMap road graph). Invented details: the businesses, their names, prices and
// takings. None is a real shop, and they stand on streets, not on anybody's door (docs/REALISM.md).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "PropertySystem.generated.h"

class ADeliverySystem;
class UInstancedStaticMeshComponent;
class UStaticMesh;

UCLASS()
class UNeonTorinoProperties : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TMap<FString, float> Tills; // the ones bought, by their id in gameplay.json of the zone: euros waiting in each

	// how it was until January 2027, by number: only read
	UPROPERTY()
	TArray<int32> Owned;

	UPROPERTY()
	TArray<float> Till;
};

struct FBusiness
{
	FString Id, Italian, English;
	FVector2D P = FVector2D::ZeroVector;
	FString Street;
	int32 Price = 0;
	bool bMine = false;
	float Till = 0.f;
	float Shut = 0.f; // seconds without takings (Player/Racket)
};

UCLASS()
class APropertySystem : public AActor
{
	GENERATED_BODY()

public:
	APropertySystem();

	virtual void Tick(float DeltaSeconds) override;

	// B: buys the one the player stands on, if there is enough money
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Businesses")
	void Buy();

	// the till is emptied and nothing comes in for a while; how much was in it
	int32 Rob(int32 Index, float Seconds);
	// for the tests
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Businesses")
	FVector2D GetPlace(int32 Index) const { return All.IsValidIndex(Index) ? All[Index].P : FVector2D::ZeroVector; }

	// for the HUD
	const TArray<FBusiness>& GetAll() const { return All; }
	int32 GetHere() const { return Here; } // the one under the player, or INDEX_NONE
	int32 GetTakings() const { return SayTime > 0.f ? Takings : 0; } // just collected
	bool IsTooDear() const { return SayTime > 0.f && bTooDear; }
	int32 PerMinute(const FBusiness& One) const { return FMath::Max(1, FMath::RoundToInt(One.Price / PaysBackIn)); }

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Businesses")
	float PaysBackIn = 30.f; // minutes of play in which a business earns its price

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Businesses")
	float TillHolds = 10.f; // minutes of takings, then it is full: go and collect

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Businesses")
	float Radius = 500.f; // cm

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Rings;

	UPROPERTY()
	TObjectPtr<UStaticMesh> Cube;

	UPROPERTY()
	TObjectPtr<ADeliverySystem> Purse;

	TArray<FBusiness> All;
	int32 Here = INDEX_NONE, Takings = 0;
	float SayTime = 0.f, NextSave = 60.f;
	bool bTooDear = false;

	void Paint(int32 Index);
	void Save() const;
};
