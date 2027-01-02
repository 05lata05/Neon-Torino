// Ramps to jump from with the car: a plywood board on a steel frame, red and white edge, on lawns and squares with a free run before and
// behind. Every jump is paid by its length (Player/CarHandling); the first good one from each ramp is worth more and is kept
// between games. Made by Transit/TransitSubsystem in the SantaRita level.
//
// Invented details: the ramps themselves, none exists; their places were chosen by hand among those where nothing stands on
// 30 m before and 50 m behind (OpenStreetMap, checked in the level).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "StuntRamps.generated.h"

class UInstancedStaticMeshComponent;

UCLASS()
class UNeonTorinoRamps : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<bool> Done; // by number of ramp: new ones go at the end of the list
};

UCLASS()
class AStuntRamps : public AActor
{
	GENERATED_BODY()

public:
	AStuntRamps();

	// a jump that began at From, Metres long: the prize for the first one from a ramp, 0 for all others
	int32 Flown(const FVector& From, float Metres);
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Ramps")
	int32 GetNum() const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Ramps")
	int32 GetDone() const;
	// foot of the board on the ground, and the way up
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Ramps")
	FTransform GetRamp(int32 Index) const;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Neon Torino|Ramps")
	TObjectPtr<UInstancedStaticMeshComponent> Boards;
	UPROPERTY(VisibleAnywhere, Category = "Neon Torino|Ramps")
	TObjectPtr<UInstancedStaticMeshComponent> Frames;
	UPROPERTY(VisibleAnywhere, Category = "Neon Torino|Ramps")
	TObjectPtr<UInstancedStaticMeshComponent> Reds;
	UPROPERTY(VisibleAnywhere, Category = "Neon Torino|Ramps")
	TObjectPtr<UInstancedStaticMeshComponent> Whites;
	TArray<FTransform> Ramps; // gameplay.json of the zone
	TArray<bool> Done;
};
