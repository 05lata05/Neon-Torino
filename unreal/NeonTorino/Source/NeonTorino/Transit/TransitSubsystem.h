// The list of the systems of the city (trams, facades, shops, traffic, people, jobs, weather …): puts each into the SantaRita
// level when play starts, so nobody has to place them by hand, and finds them for each other (City/CitySystems.h). If one
// is already in the level (placed to tweak its settings), that one is used.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "TransitSubsystem.generated.h"

UCLASS()
class UTransitSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	// the one of this class in the level, nullptr if there is none; use FindSystem of City/CitySystems.h
	AActor* Find(UClass* Class);

private:
	template <class T>
	void Begin(UWorld& World);

	TMap<UClass*, TWeakObjectPtr<AActor>> Found;
};
