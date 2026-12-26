// What the player's car hits moves: parked cars, bins, benches, railings, containers, bollards and street lamps are drawn as
// thousands of fixed copies (City/StreetScene, City/CityProps); just before the car touches one, its copy is taken away and
// a real body with its own weight is put in its place, so the blow is an ordinary one between two bodies.
// It also draws the black marks of the player's tyres when they slide on dry asphalt.
// Traffic lights, trees, trams' poles and fountains stay fixed. Spawned automatically in the SantaRita level by UTransitSubsystem.
//
// Invented details: the weights, the speed one needs to knock each thing over, when a tyre leaves a mark.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StreetPhysics.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class AStreetPhysics : public AActor
{
	GENERATED_BODY()

public:
	AStreetPhysics();
	virtual void Tick(float DeltaSeconds) override;

	// bodies kept at most: the oldest disappears, when nobody looks at it
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street physics", meta = (ClampMin = "4", ClampMax = "200"))
	int32 MaxBodies = 40;

	int32 GetNumBodies() const { return Bodies.Num(); }

private:
	struct FThing
	{
		const TCHAR* Name; // the asset's name starts so
		float Mass;        // kg
		float Speed;       // cm/s of the car that knock it over
	};
	static const FThing* Find(const UStaticMesh* Mesh);
	void DrawMarks(const class ANeonTorinoPawn* Car);
	void Free(UInstancedStaticMeshComponent* From, int32 Index, const FThing& Thing);

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Bodies;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> Marks; // a flat piece for every half metre, the oldest used again
	int32 NextMark = 0;

	UPROPERTY()
	TObjectPtr<class UPhysicalMaterial> Slippery; // tyres of a parked car pushed sideways
	float SinceBlow = 100.f; // seconds
	FVector LastMark[4];
	bool bMarking[4] = {false, false, false, false};
};
