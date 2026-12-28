// Traffic: cars that drive on the real roads of Santa Rita around the player, from the road graph exported from
// OpenStreetMap (unreal/import/santa_rita_data.json: streets with class, lanes, one-way and speed limit).
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand.
//
// How it works: a fixed number of cars lives within DespawnDistance of the player; one that gets farther away, or is
// wrecked, comes back somewhere out of sight. A car follows the right-hand lane of its edge of the graph, chooses the
// next edge before the junction (no U-turns unless the road ends), bends through the junction on a curve and slows
// down for it. It keeps its distance from the cars ahead, stops for the player, people and trams (a sweep in front of
// it), waits at the red lights and lets one car at a time through the other junctions.
// Hit by the player it becomes a physics body, as in the game this one is inspired by.
//
// Police: crashing into cars, hitting people and stealing cars from the traffic make the player wanted (1 to 5 stars). Up
// to 6 police cars then come by the shortest way along the road graph, faster than the others and through the red
// lights. Out of their sight for a while the stars go; stopped next to one of them, the player is fined and let go.
// Rules and numbers from the browser game (POLICE in src/config.js). Invented: no real police force is portrayed.
//
// Buses: 12 m long, mostly on the streets at least 9 m wide or with a bus stop; they halt at the real bus stops of OpenStreetMap. Their lines are
// not followed: at a junction they choose like the others. No doors open yet. Taxis and vans drive as cars do.
//
// Real data: the roads, the bus stops, their direction and speed limits, which junctions have traffic lights (the ones mapped, as
// placed by tools/street_scene.py). Invented details: number and kind of cars, colours, speeds below the limit,
// lane positions (derived from the width rule of tools/export_gltf.mjs, inside the parked cars), light phases (17 s
// per direction, 3 of them all red), who goes first at a junction.
// Models: SM_Car_*_Body and SM_Car_Wheel of art/ASSETS.md (A6), found under /Game/Art; boxes when they are missing.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "City/SantaRitaData.h"
#include "CityTraffic.generated.h"

class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;

USTRUCT()
struct FTrafficCar
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body = nullptr;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels; // front left, front right, rear left, rear right

	int32 Model = 0;
	bool bPolice = false, bBus = false;
	int32 Edge = INDEX_NONE, Next = INDEX_NONE;
	float Lane = 0.f;        // -1 … 1: which half of a wide one-way street
	bool bTurning = false;   // on the curve between Edge and Next
	float S = 0.f;           // cm along the lane, or along the curve
	float Speed = 0.f;       // cm/s
	float Spin = 0.f;        // degrees the wheels have turned
	float Clear = 1e9f;      // free distance ahead found by the last sweep
	float NextSweep = 0.f;   // world time of the next one
	float Stuck = 0.f;       // seconds standing still
	float Strength = 100.f;  // what is left before it stops for good (Player/Weaponry)
	float WreckedAt = -1.f;  // world time of the crash, -1: driving
	FVector2D P = FVector2D::ZeroVector, Dir = FVector2D(1, 0); // on its path: the middle of a car, the front axle of a bus
	FVector2D Middle = FVector2D::ZeroVector, Heading = FVector2D(1, 0); // of the body: a bus drags its tail through the bends
	FVector2D Tail = FVector2D::ZeroVector; // rear axle of a bus
	int32 Served = INDEX_NONE; // last stop of this edge where the bus has been
	float Halt = 0.f;          // seconds left at the stop
};

UCLASS()
class ACityTraffic : public AActor
{
	GENERATED_BODY()

public:
	ACityTraffic();

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	FString DataFile = TEXT("../import/santa_rita_data.json");

	// only read for the positions of the traffic lights
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	FString ScatterFile = TEXT("../import/santa_rita_scatter.json");

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic", meta = (ClampMin = "0", ClampMax = "200"))
	int32 NumCars = 50;

	// how many of them are buses, mostly on the wide streets, halting at the real bus stops
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic", meta = (ClampMin = "0", ClampMax = "30"))
	int32 NumBuses = 6;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	float SpawnDistance = 11000.f; // cm: cars appear at least this far from the player

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	float DespawnDistance = 26000.f; // cm

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	float CruiseSpeed = 1150.f; // cm/s (41 km/h), when the street has no lower limit

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	float Acceleration = 180.f; // cm/s²

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Traffic")
	float Braking = 350.f; // cm/s²

	virtual void Tick(float DeltaSeconds) override;

	// where the cars on the road are, for their headlights (City/CityWeather)
	void GetDrivingCars(TArray<FTransform>& Out) const;
	// for the siren (City/CityAudio)
	bool GetNearestPolice(const FVector& From, FVector& Out) const;

	// something the player did: raises the wanted level to at least Level, or by one when it is already there
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Traffic")
	void AddHeat(int32 Level);
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Traffic")
	int32 GetWanted() const { return Wanted; }

	// a blow or a shot: Dent in m/s as for a crash, Damage out of 100. False: it is not one of the cars
	bool Strike(UPrimitiveComponent* Which, const FVector& At, const FVector& Push, float Dent, float Damage);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Traffic")
	float GetNearestPolice() const { return NearestPolice; } // for the tests
	FString GetTakenTo() const { return TakenTo; } // the station of the last arrest
	void SeenFromAbove() { FromAbove = 0.5f; } // Transit/PoliceHelicopter
	// the nearest police cars of a chase, at most Most
	void GetPoliceCars(const FVector& From, int32 Most, TArray<FTransform>& Out) const;
	void Forget() { Wanted = 0; } // the police give up
	// what the last arrest cost, shown by the HUD for a few seconds; 0: nothing to show
	int32 GetFine() const { return FineTime > 0.f ? Fine : 0; }

	// the player steals the nearest slow car within Reach (cm): it leaves the traffic, the caller puts a vehicle in its place
	bool TakeCar(const FVector& At, float Reach, FTransform& OutPlace, int32& OutModel, UMaterialInterface*& OutPaint);

protected:
	virtual void BeginPlay() override;

private:
	struct FEdge
	{
		int32 From = 0, To = 0;
		FVector2D A, B, Dir;      // node to node, cm
		float Length = 0.f;
		float Offset = 0.f;       // cm to the right of the axis, for a two-way street
		float Spread = 0.f;       // cm from the axis for each half of a wide one-way street
		float Limit = 1150.f;     // cm/s
		float Trim = 0.f;         // cm cut at both ends, where the junction curves start
		bool bBus = false;        // wide enough for a bus, and part of a way that does not end
		bool bBusy = false;       // where buses mostly go: at least 9 m wide, or with a bus stop
		TArray<float> Stops;      // bus stops on its right: cm from A
	};

	struct FNode
	{
		FVector2D P;
		TArray<int32> Out;        // edges leaving it
		int32 Degree = 0;         // different neighbours
		bool bLights = false;
		int32 Group = INDEX_NONE; // first node of the same large junction: its lights change together
		FVector2D Axis = FVector2D(1, 0); // direction that has the first green
		int32 Holder = INDEX_NONE; // car crossing it, for junctions without lights
		float HeldAt = 0.f;
	};

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<FTrafficCar> Cars;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMesh>> BodyMeshes; // one per model, null: a box

	UPROPERTY()
	TObjectPtr<UStaticMesh> WheelMesh;

	UPROPERTY()
	TObjectPtr<UStaticMesh> Cube;

	UPROPERTY()
	TArray<TObjectPtr<UMaterialInterface>> Paints;

	int32 Wanted = 0, Fine = 0;
	float Unseen = 0.f, Caught = 0.f, FineTime = 0.f, HeatPause = 0.f, NextWays = 0.f; // seconds
	TArray<float> Way; // cm by road from every junction to the player
	TArray<FEdge> Edges;
	TArray<FNode> Nodes;

	// a traffic light of the street scene, whose green or red lamp follows the phase of its junction
	struct FSignal
	{
		FVector At;       // foot of the pole
		FRotator Face;    // towards the cars that must look at it
		int32 Node = INDEX_NONE;
		int32 State = -1; // 1 red, 0 green, -1 not shown yet
	};
	TArray<FSignal> Signals;
	float NextSignals = 0.f; // seconds

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> GreenLamps;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> RedLamps;

	void MakeSignals();
	void UpdateSignals(float Dt);
	FRandomStream Random;
	static constexpr float RoadZ = 8.f; // height of the asphalt in tools/export_gltf.mjs (cm)

	bool ReadRoads();
	void FindArt();
	void MakeCar(FTrafficCar& Car);
	bool Spawn(int32 Index, bool bAnywhere);
	void Drive(int32 Index, float Dt, const FVector& Player);
	int32 ChooseNext(int32 Edge, bool bBus = false);
	void ReadStops(const FSantaRitaData& Data);
	static void Follow(FTrafficCar& Car); // Middle and Heading from P and Dir
	static float Nose(const FTrafficCar& Car); // cm from P to its front
	// police: the edge that leads to the player by the shortest way
	int32 ChooseChase(int32 Edge) const;
	void UpdatePolice(float Dt, const APawn* Pawn);
	FString TakenTo;
	float FromAbove = 0.f; // seconds the helicopter still counts as having seen the player
	float NearestPolice = 0.f; // cm
	int32 PoliceWanted() const; // cars for the present level
	bool RedLight(const FNode& Node, const FVector2D& Dir) const;
	// start and end of the lane of an edge, junctions cut off
	void LaneOf(int32 Edge, float Lane, FVector2D& OutStart, FVector2D& OutEnd) const;
	float SweepAhead(const FTrafficCar& Car) const;
	void Pose(FTrafficCar& Car, float Dt);
	void Release(int32 Index);
	void Wreck(int32 Index, const FVector& Velocity); // no longer drives, only a body

	UFUNCTION()
	void OnCarHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
};
