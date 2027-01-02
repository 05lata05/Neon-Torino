// People on the sidewalks of Santa Rita, around the player.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand.
//
// How it works: a fixed number of people lives within DespawnDistance of the player; one that gets farther away comes
// back somewhere else, out of sight. A person walks along one side of a street, turns the corner onto the next one
// and turns back where there is no room. On the way some cross at a zebra: they wait at the kerb until the cars have the red, or have
// stopped (Transit/CityTraffic), and go; some go into an open shop and come out later with their shopping (City/ShopInteriors); some wait
// at a bus or tram stop, get on by the open doors of what comes, and others get off there. The last ones of the list are the neighbours (City/Neighbours): always the same, on their own block at
// their own hours. Legs and arms swing with the distance walked. Someone hit
// by a vehicle falls (the capsule becomes a physics body) and is replaced after a while. Whoever sees a fight or hears
// a shot runs the other way.
//
// Each has an errand that suits the day, the hour and the weather (City/CityCalendar): to work, to school, shopping, with the dog, with a
// pram, running, by bicycle, on the phone; umbrellas come out in the rain, and how many people are about changes too.
//
// Real data: the streets (OpenStreetMap road graph). From tools/street_scene.py (`walks` in santa_rita_scatter.json):
// how far from the axis of each street there is a strip free of parked cars, trees and houses; the zebras and the ways over them
// (`zebras`, `crossings`). The stops of buses and trams, the shops and their doors.
// Invented details: number, looks, speed and errands of the people; bicycles ride slowly on the sidewalk; how many cross, go
// into a shop or wait at a stop, and for how long; they never cross away from a zebra.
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

// one straight piece of what a person does away from their sidewalk
struct FPersonStep
{
	enum class EKind : uint8 { Go, Cross, Shop, Stop, Ride } Kind = EKind::Go; // Shop, Stop, Ride: what happens at the end of it
	FVector2D To = FVector2D::ZeroVector;
	int32 Which = INDEX_NONE; // zebra, shop, stop
	float Up = 0.f;			  // cm above the sidewalk
	int32 Path = INDEX_NONE;  // the sidewalk they are on from here
};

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

	int32 Clothes = 0;
	TArray<FPersonStep> Steps; // still to do, once at To
	FPersonStep Now;		   // the one being done
	bool bAside = false;	   // off the sidewalk
	bool bAsks = false;		   // at the kerb, waiting to cross
	int32 Shop = INDEX_NONE, Stop = INDEX_NONE; // the one they are in, or wait at
	float Until = 0.f, NextAsk = 0.f;			// world time
	float Up = 0.f;
	float Going = 1.f; // 0 standing … 1 walking, for the legs
	int32 Last = INDEX_NONE; // the crossing just used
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
	// for the tests: 0 waiting at a kerb, 1 on a zebra, 2 in a shop, 3 waiting at a stop, 4 getting on or off: how many now, the nearest,
	// and how many times since the beginning (0 crossed, 1 gone into a shop, 2 come out, 3 got on, 4 got off, 5 gave up waiting)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	int32 CountDoing(int32 What, FVector Near, FVector& Nearest) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|People")
	int32 GetTally(int32 What) const { return What >= 0 && What < UE_ARRAY_COUNT(Tally) ? Tally[What] : 0; }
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
	// the paths by the square of CellSize their middle is in: to look only near the player, however large the map
	static constexpr double CellSize = 10000.0; // cm
	TMap<FIntPoint, TArray<int32>> Cells;
	double LongestHalf = 0.0; // cm, of the paths
	void PathsNear(const FVector2D& Place, double Reach, TArray<int32>& Out) const; // those that come within Reach cm
	FRandomStream Random;
	static constexpr float GroundZ = 5.f; // height of the sidewalks in tools/export_gltf.mjs (cm)

	// what one can do along a strip, at S cm from its beginning
	struct FChance
	{
		FPersonStep::EKind Kind = FPersonStep::EKind::Go; // Cross, Shop, Stop
		int32 Which = INDEX_NONE;
		float S = 0.f;
		bool bBack = false; // a crossing used from its far end
	};
	TArray<TArray<FChance>> Chances; // of each path
	struct FCrossing
	{
		int32 Path[2] = {INDEX_NONE, INDEX_NONE}; // at its two ends, and where along them
		float S[2] = {0.f, 0.f};
		TArray<TPair<int32, int32>> Zebras; // and the side (1: right) where one leaves it, going forwards
	};
	TArray<FCrossing> Crossings;
	struct FZebraPlace
	{
		FVector2D P, Right; // its middle; across the road
		float Half = 0.f;
	};
	TArray<FZebraPlace> Zebras;
	struct FDoorway
	{
		FVector2D Out, In; // in front of the door, and past it
		int32 Path = INDEX_NONE;
		float S = 0.f;
	};
	TMap<int32, FDoorway> Doorways; // by shop
	struct FStopPlace
	{
		FVector2D P, Along, Road; // on the sidewalk; unit vectors along it and towards the road
		int32 Path = INDEX_NONE;
		float S = 0.f;
		bool bOpen = false; // something has its doors open there
		FVector Door, In;
		int32 GetOff = 0;	  // still to come out
		float NextOff = 0.f;
	};
	TArray<FStopPlace> Stops;
	float NextStops = 0.f;
	int32 Tally[6] = {};

	void ReadCrossings(const struct FSantaRitaData& Data, const struct FSantaRitaData& Scatter, const TArray<FIntPoint>& Walks);
	void ReadStops(const struct FSantaRitaData& Data);
	void FindShops();
	void AddChance(int32 Path, FPersonStep::EKind Kind, int32 Which, float S, bool bBack = false); // on both directions of the strip
	int32 NearestPath(const FVector2D& P, double Reach, float& S) const;
	void Choose(FCityPerson& Person);		 // at the beginning of a stretch: something to do on the way, or nothing
	void Rejoin(FCityPerson& Person, int32 Path, float S); // the last step: back on a sidewalk
	void Arrived(FCityPerson& Person, float Time);
	bool Stands(FCityPerson& Person, float Time, float Dt); // true: they do not walk now
	static float PaceOver(const FCityPerson& Person); // cm/s on a zebra
	void Forget(FCityPerson& Person);
	int32 Crowd(int32 Stop) const; // how many wait there
	void WaitAt(FCityPerson& Person, int32 Stop, float Time);
	void UpdateStops(float Time, const FVector2D& Player);
	FCityPerson* Spare(const FVector2D& Player, const FVector2D& Look); // somebody nobody sees, for another part
	bool ComeOut(const struct FShopLeaver& Leaver, const FVector2D& Player, const FVector2D& Look);

	UPROPERTY()
	TObjectPtr<class ACityTraffic> Traffic;
	UPROPERTY()
	TObjectPtr<class AShopInteriors> Shops;
	UPROPERTY()
	TObjectPtr<class ATramNetwork> Trams;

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
	void Equip(FCityPerson& Person, int32 Errand = INDEX_NONE); // an EErrand, or the one the hour suggests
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
