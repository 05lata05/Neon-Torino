// The player's garage: a green ring of light on a street near the Santuario. B in a car puts it away (six places), a number
// key on foot takes one out again, with its paint and its damage. What is in there is kept from one game to the next.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; the keys are read by ANeonTorinoPlayerController.
//
// Real data: the street it stands on (OpenStreetMap road graph). Invented details: the garage itself, its six places.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "CarGarage.generated.h"

class ANeonTorinoPawn;
class UMaterialInterface;
class UInstancedStaticMeshComponent;

USTRUCT()
struct FGarageCar
{
	GENERATED_BODY()

	UPROPERTY()
	int32 Model = INDEX_NONE; // of Transit/CarModels; INDEX_NONE: the car the game starts with

	UPROPERTY()
	FString Paint; // path of the material, empty: the model's own

	UPROPERTY()
	float Health = 100.f;
};

UCLASS()
class UNeonTorinoGarage : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<FGarageCar> Cars;
};

UCLASS()
class ACarGarage : public AActor
{
	GENERATED_BODY()

public:
	ACarGarage();

	virtual void Tick(float DeltaSeconds) override;

	static constexpr int32 Places = 6;

	bool IsHere() const { return bHere; } // the player stands in the ring
	bool IsFull() const { return Cars.Num() >= Places; }
	const TArray<FGarageCar>& GetCars() const { return Cars; }
	FVector2D GetPlace() const { return Place; }
	static FLinearColor Colour() { return FLinearColor(0.2f, 0.9f, 0.35f); }
	static FString NameOf(const FGarageCar& Car, bool bItalian);

	// remembers the car; whoever calls takes it off the street
	void PutAway(const ANeonTorinoPawn& Car);
	// where a car comes out, along the street
	FTransform GetWayOut() const;
	void TakenOut(int32 Index);

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Garage")
	float Radius = 550.f; // cm

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UInstancedStaticMeshComponent> Ring;

	UPROPERTY()
	TArray<FGarageCar> Cars;

	FVector2D Place = FVector2D(1e9, 1e9); // far from everything until the data gives one
	float Yaw = 0.f;
	bool bHere = false;

	void Save() const;
};
