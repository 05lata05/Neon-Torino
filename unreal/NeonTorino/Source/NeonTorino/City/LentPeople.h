// What City/HomePeople, City/RoomPeople and City/CityGroups have in common: a fixed number of bodies lent to the places nearest
// to the player. A few times a second the actor looks who should be seen now; nobody appears or vanishes in view, unless the clock
// or the player jumped. A new kind of people who stay somewhere begins from here. Who walks the streets is in City/CityPeople.
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LentPeople.generated.h"

class ACityWeather;

UCLASS(Abstract)
class ALentPeople : public AActor
{
	GENERATED_BODY()

public:
	ALentPeople();

protected:
	UPROPERTY()
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<FWalkingBody> People;

	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	float Clock = 0.f; // seconds of play

	// in the constructor: the points the bodies hang from
	void MakePlaces(int32 Num, TArray<TObjectPtr<USceneComponent>>& Out);
	// once the bodies are built
	void CastNoShadows();
	// the player, nullptr while the player or the weather is not there yet
	const APawn* FindPlayer();
	// is it time to look again? every Every seconds
	bool IsTimeToLook(float Every);
	void GetView(FVector& Eye, FVector& Ahead) const;
	// call it once for each look: true after a jump in time, or of more than Far cm, when everything may change at once
	bool HasJumped(const FVector& Eye, double Far);
	// is a head in front of the player, nearer than Watched cm, with no wall between?
	bool CanSeeHead(const FVector& Eye, const FVector& Ahead, const FVector& Head, double Watched) const;

private:
	float NextLook = 0.f, SeenHour = -1.f;
	int32 SeenDay = -1;
	FVector SeenEye = FVector::ZeroVector;
};
