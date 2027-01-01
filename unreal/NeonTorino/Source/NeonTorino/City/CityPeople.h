// People on the sidewalks of Santa Rita, around the player.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand.
//
// How it works: a fixed number of people lives within DespawnDistance of the player; one that gets farther away comes
// back somewhere else, out of sight. A person walks along one side of a street, turns the corner onto the next one
// without crossing, and turns back where there is no room. The last ones of the list are the neighbours (City/Neighbours): always the same, on their own block at
// their own hours. Legs and arms swing with the distance walked. Someone hit
// by a vehicle falls (the capsule becomes a physics body) and is replaced after a while. Whoever sees a fight or hears
// a shot runs the other way.
//
// Each has an errand that suits the day, the hour and the weather (City/CityCalendar): to work, to school, shopping, with the dog, with a
// pram, running, by bicycle, on the phone; umbrellas come out in the rain, and how many people are about changes too.
//
// Real data: the streets (OpenStreetMap road graph). From tools/street_scene.py (`walks` in santa_rita_scatter.json):
// how far from the axis of each street there is a strip free of parked cars, trees and houses.
// Invented details: number, looks, speed and errands of the people; bicycles ride slowly on the sidewalk; they never cross the road, enter shops or wait at stops.
// Models: SM_Life_* (what they carry, art/tools/build_street_life.py), SM_Person_A…H with their limbs (art/ASSETS.md, A6), in eight colours of clothes each, found under /Game/Art; without them nobody is
// drawn and the actor switches itself off.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CityCalendar.h"
#include "PeopleTalk.h"
#include "SantaRitaData.h"
#include "WalkingBody.h"
#include "CityPeople.generated.h"

class UCapsuleComponent;

USTRUCT()
struct FCityPerson
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UCapsuleComponent> Capsule = nullptr;

	UPROPERTY()
	FWalkingBody Body;

	UPROPERTY()
	TArray<TObjectPtr<class UStaticMeshComponent>> Things; // what they carry, push, ride

	UPROPERTY()
	TObjectPtr<class UStaticMeshComponent> Umbrella = nullptr;

	int32 Neighbour = INDEX_NONE; // City/Neighbours: one of those who are met again
	EErrand Errand = EErrand::Stroll;
	ECharacter Character = ECharacter::Cheerful;
	int32 Spoken = 0;		 // times the player spoke to them
	float StandsUntil = -1.f; // seconds: they have stopped to talk
	bool bWet = false; // the umbrella is open
	int32 Look = 0;
	bool bShadows = true; // of arms and legs
	int32 Path = INDEX_NONE, Next = INDEX_NONE;
	FVector2D From = FVector2D::ZeroVector, To = FVector2D::ZeroVector; // the straight stretch being walked
	float S = 0.f;          // cm along it
	float Speed = 130.f;    // cm/s
	float Walked = 0.f;     // cm, for the swing of the legs
	float Yaw = 0.f;
	float FallenAt = -1.f;  // world time, -1: on their feet
	float Strength = 100.f; // what is left before they fall
	float Fear = 0.f;       // seconds they still run
	FVector2D P = FVector2D::ZeroVector;
};

UCLASS()
class ACityPeople : public AActor
{
	GENERATED_BODY()

public:
	ACityPeople();

	UPROPERTY(EditAnywhere, Category = "Neon Torino|People")
	FString DataFile = TEXT("../import/santa_rita_data.json");

	UPROPERTY(EditAnywhere, Category = "Neon Torino|People")
	FString ScatterFile = TEXT("../import/santa_rita_scatter.json");

	UPROPERTY(EditAnywhere, Category = "Neon Torino|People", meta = (ClampMin = "0", ClampMax = "300"))
	int32 NumPeople = 80;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|People")
	float SpawnDistance = 6000.f; // cm: people appear at least this far from the player

	UPROPERTY(EditAnywhere, Category = "Neon Torino|People")
	float DespawnDistance = 14000.f; // cm

	virtual void Tick(float DeltaSeconds) override;

	// the nearest point where one can stand on a sidewalk; false if there is none within Reach (cm)
	bool NearestSidewalk(const FVector2D& P, float Reach, FVector2D& Out) const;

	// someone is hit (Player/Weaponry): Damage out of 100, at zero they fall. False: it is nobody, or they lie already
	bool Strike(const UPrimitiveComponent* Which, const FVector& Push, float Damage);
	// whoever is near runs away from At for a while
	void Scare(const FVector& At, float Radius);
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	int32 CountRunning() const;

	// key G: speak to who is in front. False: there is nobody
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	bool Talk();
	// what they say, or the offer to speak; empty when there is nobody
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	FString GetWords(bool bItalian) const;

	// for the tests: where a neighbour is (zero: not about), and how well they know the player
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	FVector FindNeighbour(int32 Index, FString& Name, int32& Days, FVector& Forward) const;
	// for the tests: how many are about, and with which errand (as EErrand; -1: all)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	int32 CountErrand(int32 Errand) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	FVector FindErrand(int32 Errand, FVector Near, FVector& Forward) const;

protected:
	virtual void BeginPlay() override;

private:
	// one side of a street, walked in one direction
	struct FPath
	{
		int32 FromNode = 0, ToNode = 0;
		FVector2D A, Dir;     // start of the strip and direction (unit)
		float Length = 0.f;
		int32 Side = 1;       // +1: the road is on the left of who walks, -1: on the right
		int32 Back = INDEX_NONE; // the same strip in the other direction
	};

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<FCityPerson> People;

	TArray<FPath> Paths;
	TArray<TArray<int32>> Leaving; // paths by the node they start from
	FRandomStream Random;
	static constexpr float GroundZ = 5.f; // height of the sidewalks in tools/export_gltf.mjs (cm)

	bool ReadStreets();
	bool MakePerson(FCityPerson& Person);
	bool Spawn(int32 Index, bool bAnywhere);
	bool Arrive(FCityPerson& Person); // a neighbour, on their own block
	void Place(FCityPerson& Person, int32 Path, float S);
	void Hide(FCityPerson& Person);
	bool Known(FCityPerson& Person); // what a neighbour says of their own; false: as everybody
	int32 NextPath(int32 Path) const;
	// where a strip meets the next one
	FVector2D CornerOf(int32 Path, int32 Next) const;
	void Pose(FCityPerson& Person);
	void Equip(FCityPerson& Person);
	void Handle(FCityPerson& Person);

	UPROPERTY()
	TObjectPtr<class ACityWeather> Weather;
	int32 Facing = INDEX_NONE, Speaker = INDEX_NONE; // who one could speak to; who speaks
	FSaid Said;
	UPROPERTY()
	TObjectPtr<class UNeonTorinoNeighbours> Friends;
	TArray<int32> Homes; // path nearest to the block of each neighbour
	float SaidUntil = -1.f;
	int32 Wanted = 0; // people about now, of NumPeople
	float NextCount = 0.f;
	void TurnBack(FCityPerson& Person);
	void Fall(FCityPerson& Person, const FVector& Push);

	UFUNCTION()
	void OnPersonHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
};
