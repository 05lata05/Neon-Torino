// People who stay where they are: friends who stop to chat on the sidewalk, old people and couples on the benches, customers at the tables
// that the bars put outside, parents and pupils at the gates of the schools.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. The places come from tools/street_scene.py (`groups` and `tables` of
// unreal/import/santa_rita_scatter.json), always off the strip where the passers-by of City/CityPeople walk; the benches are the ones already
// drawn by City/StreetScene and City/CityProps. Who is there is a function of day, hour, weather and place (City/CityCalendar) and nothing is
// saved. A fixed number of people is lent to the places nearest to the player; nobody appears or vanishes while the player is
// looking at them from near, unless the hour is changed. The tables are out while their bar is open (City/ShopInteriors) and it does not pour.
//
// One cannot walk through them. They jump aside when a vehicle comes at them and crouch when they hear a shot; nobody here can be hurt: they are
// no target for the weapons, which stay in the pocket near the gate of a school while there are pupils (Player/Weaponry).
//
// Real data: schools and their kind, shops and their places, streets (OpenStreetMap); many of the benches, the days of school (City/CityCalendar).
// Invented details: who stops, where and for how long, what they say; which bars have tables outside (the city's permits are not in the
// data) and how many; the parasols; the hours of the schools, the same as in City/RoomPeople.
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CityGroups.generated.h"

class ACityWeather;
class AShopInteriors;
class UCapsuleComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UInstancedStaticMeshComponent;

UCLASS()
class ACityGroups : public AActor
{
	GENERATED_BODY()

public:
	ACityGroups();
	virtual void Tick(float DeltaSeconds) override;

	// key G: who is in front of the player answers. False: nobody
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	bool Talk();
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	FString GetWords(bool bItalian) const;

	// a shot was heard at At: whoever is within Radius (cm) crouches for a while
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	void Scare(FVector At, float Radius);
	// something at From moves at Velocity (cm/s): who is in its way jumps aside
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	void Threaten(FVector From, FVector Velocity);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	bool IsNearPupils() const { return bPupils; }

	// for the tests. Kind: 0 on a bench, 1 at a table, 2 in the street, 3 by a bar, 4 at the gate of a school; -1 all
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	int32 CountPlaces(int32 Kind) const;
	// people in the whole city at this hour of today
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	int32 CountThere(int32 Kind) const;
	// people shown now; the nearest group with somebody in the whole city, and which way it is turned (zero: none)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	int32 CountShown(int32 Kind) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	FVector FindGroup(int32 Kind, int32 Least, FVector Near, FVector& Forward) const;
	// how far from their place the ones shown are, at most (cm)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Groups")
	float GetFarthest() const;

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 NumPeople = 40, Most = 4; // Most: in one place

	enum EKind : uint8
	{
		Bench,
		Table,
		Street,
		Bar,
		Gate,
		NumKinds
	};
	struct FSite
	{
		FVector At = FVector::ZeroVector; // on the ground, cm
		float Yaw = 0.f;				  // of the bench's front, of the line of chairs, of the street
		EKind Kind = Street;
		int32 Stage = -1, Shop = INDEX_NONE;
		bool bParasol = false, bOut = false; // tables: on the sidewalk now
		TWeakObjectPtr<UInstancedStaticMeshComponent> Drawn; // the bench: a car can knock it over
		int32 Copy = INDEX_NONE;
	};
	// where one of them is, and who they are
	struct FMember
	{
		FVector At = FVector::ZeroVector;
		float Yaw = 0.f;
		int32 Look = 0, Clothes = 0;
	};
	enum EThing : uint8
	{
		Nothing,
		Backpack,
		Shopping,
		Phone,
		Cup
	};
	struct FGuest
	{
		int32 Site = INDEX_NONE, Seat = 0, Num = 1; // Num: how many they are
		FMember Me;
		EThing Thing = Nothing;
		FVector2D Off = FVector2D::ZeroVector, Goal = FVector2D::ZeroVector; // out of the way
		float Calm = 0.f, Low = 0.f, Down = 0.f; // seconds before coming back; seconds crouching; how low, 0…1
		float Yaw = 0.f, Turned = 0.f, Walked = 0.f;
	};

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;
	UPROPERTY()
	TArray<TObjectPtr<UCapsuleComponent>> Places;
	UPROPERTY()
	TArray<FWalkingBody> People;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Things;
	UPROPERTY()
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Tables;
	UPROPERTY()
	TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Parasols; // by colour
	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;
	UPROPERTY()
	TObjectPtr<AShopInteriors> Shops;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMesh>> Models; // by EThing

	TArray<FSite> Sites;
	TArray<TPair<int32, int32>> Shades; // of each site: colour and copy of its parasol (-1: none)
	TMap<FIntPoint, TArray<int32>> Cells;
	TArray<FGuest> Guests; // one for each of People
	bool Shadows[NumPeople]; // of their arms and legs
	bool bBenches = false, bPupils = false;
	float Clock = 0.f, NextLook = 0.f, SeenHour = -1.f;
	int32 SeenDay = -1, Facing = INDEX_NONE, Spoken = 0;
	FVector SeenEye = FVector::ZeroVector;
	FString SaidItalian, SaidEnglish;
	float SaidUntil = -1.f;

	void FindBenches();
	int32 Add(const FSite& Site);
	bool IsOut(const FSite& Site) const; // the table, by the hour and the weather
	void PutOut(int32 Index, bool bOut);
	// who is there now: one bit for each seat
	int32 Present(int32 Index) const;
	FMember Who(int32 Index, int32 Seat, int32 Mask, EThing& Thing) const;
	bool CanSee(const FVector& Eye, const FVector& Ahead, const FVector& Feet) const;
	void Look(const FVector& Me, const FVector& Eye, const FVector& Ahead);
	void Place(int32 Index, int32 Site, int32 Seat, int32 Mask);
	void Release(int32 Index);
	void Move(FGuest& Guest, float DeltaSeconds);
	void Pose(int32 Index, const FVector& Me, float DeltaSeconds);
};
