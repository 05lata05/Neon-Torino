// Smoke of the player's car: white from the tyres that slide, grey and then black from a damaged engine. A pool of soft
// round pieces (material M_CitySmoke of unreal/scripts/weather_materials.py) that turn to the camera, grow, rise and vanish.
// Invented: everything.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CarSmoke.generated.h"

class UInstancedStaticMeshComponent;

UCLASS()
class ACarSmoke : public AActor
{
	GENERATED_BODY()

public:
	ACarSmoke();
	virtual void Tick(float DeltaSeconds) override;

	// the one of the level, made when first asked for
	static ACarSmoke* Get(UWorld* World);
	// Size: cm across when it appears; Dark: 0 white … 1 black; Dense: 0…1
	void Puff(const FVector& At, const FVector& Speed, float Size, float Dark, float Dense);

private:
	struct FPuff
	{
		FVector At = FVector::ZeroVector, Speed = FVector::ZeroVector;
		float Age = 1e3f, Life = 1.f, Size = 0.f, Dark = 0.f, Dense = 0.f;
	};
	static constexpr int32 Count = 90;
	FPuff Puffs[Count];
	int32 Next = 0;
	bool bShown = false;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> Pieces;
};
