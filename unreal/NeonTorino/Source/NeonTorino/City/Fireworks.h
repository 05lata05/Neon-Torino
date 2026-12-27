// Fireworks: at New Year from the courtyards around the player, from a little before midnight to one o'clock; on the evening of Saint
// John (24 June), the patron of Turin, over piazza d'Armi.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; nothing is drawn or moved on the other days.
//
// Real data: the two dates. Invented details: the places (the real show of Saint John is by the Po, off the map), hours, shapes and colours.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Fireworks.generated.h"

class ACityWeather;
class UInstancedStaticMeshComponent;

UCLASS()
class AFireworks : public AActor
{
	GENERATED_BODY()

public:
	AFireworks();
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Events")
	bool IsOn() const;

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 Colours = 5, Sparks = 72;

	UPROPERTY()
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Fire; // one for each colour

	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	double Clock = 0.0;
	int32 LastBang = -1;
	bool bLit = false;
	FVector Centre = FVector::ZeroVector;
};
