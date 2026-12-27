// What the calendar (City/CityCalendar) puts in fixed places: the market of Santa Rita on the central strip of corso Sebastopoli between
// corso Orbassano and via Tripoli, a football match among friends on the lawn of piazza d'Armi, the supporters in front of the stadium
// before and after a match, those who run round piazza d'Armi, the lights across the shopping streets at Christmas.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. Everything here is a function of day and hour: who plays, where the
// ball goes, who sells come out the same whenever one arrives, so what is far away costs nothing. A fixed number of people is lent to
// the event the player is near to.
//
// Real data: the paths they run on (OpenStreetMap), place of the market and its hours (Monday to Friday 7-14, Saturday 7-19, guidatorino.com), the lawn, piazzale Grande Torino, the streets.
// Invented details: number and place of the stalls, the people, days and hours of the friends' match, how many run and when, which streets have lights and
// what they look like, the supporters.
#pragma once

#include "CityCalendar.h"
#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CityEvents.generated.h"

class ACityWeather;
class UCapsuleComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UStaticMeshComponent;

enum class EHappening : uint8
{
	None,
	Market,
	Football,
	Supporters
};

UCLASS()
class ACityEvents : public AActor
{
	GENERATED_BODY()

public:
	ACityEvents();
	virtual void Tick(float DeltaSeconds) override;

	// for the tests: 1 market, 2 football, 3 supporters; 0 none
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Events")
	int32 GetNow() const { return int32(Now); }

	// how many are running round piazza d'Armi now (0 when the player is far)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Events")
	int32 GetRunners() const { return Runners; }

	// is it on at this hour of today?
	bool IsOn(EHappening What) const;

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 NumPeople = 24, Players = 10;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<TObjectPtr<UCapsuleComponent>> Stands;

	UPROPERTY()
	TArray<FWalkingBody> People;

	UPROPERTY()
	TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Stalls;

	UPROPERTY()
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Lights;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Ball;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Coats; // the goals

	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	EHappening Now = EHappening::None;
	TArray<FVector> Was;	 // where each one stood a frame ago
	TArray<float> Walked;
	float NextLook = 0.f, Clock = 0.f;
	int32 SeenDay = -1, Runners = 0;
	bool bMarketUp = false, bLightsUp = false;

	void SetUp(EHappening What);
	void HangLights();
	int32 WantRunners(const FVector& Eye) const;
	void Run(float DeltaSeconds);
	void Move(int32 Index, const FVector& At, float Yaw, float DeltaSeconds, float Fast = 1.f);
	FVector PlayerAt(int32 Index, double T) const;
	FVector BallAt(double T) const;
};
