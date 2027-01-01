// Who lives in the apartment blocks: people on the balconies, and people who leave by the front door in the morning and come home later.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. Every balcony of the facade kit is a household with habits of its own:
// old people at home, workers, students, families. Who is home, out, on the balcony or away in August is a function of day, hour and
// household (City/CityCalendar) and of the weather (City/CityWeather); nothing is saved. A fixed number of people is lent to the balconies and
// doors nearest to the player. Nobody appears or vanishes near the player's eyes, unless the hour is changed: on a balcony they come out
// of the French window and go back in, in the street they come from the door and go on along the sidewalk until nobody looks. They have no collision.
//
// Real data: the walls, floors and streets (OpenStreetMap, Arpa Piemonte), through the layout of City/FacadeKit
// (unreal/import/santa_rita_facades.json) and the free strips of the sidewalks (`walks` in santa_rita_scatter.json).
// Balconies and entrances are where tools/facade_kit.mjs puts them: their places on the wall are invented there, not here.
// Invented details: the households, their hours and habits; one in two goes out another way (garage, courtyard); washing, coffee, plants;
// windows and doors do not open, one walks through them. About one door in five has no free way to the sidewalk: nobody uses it.
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HomePeople.generated.h"

class ACityWeather;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
struct FCityDay;
struct FSantaRitaData;

UCLASS()
class AHomePeople : public AActor
{
	GENERATED_BODY()

public:
	AHomePeople();
	virtual void Tick(float DeltaSeconds) override;

	// for the tests. Kind: 0 all, 1 on a balcony, 2 leaving home, 3 coming home
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Homes")
	int32 GetShown(int32 Kind) const;
	// where the feet of the nearest one shown are (zero: nobody), and where they look
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Homes")
	FVector FindShown(int32 Kind, FVector Near, FVector& Forward) const;
	// in the whole city, in this weather at this hour of today
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Homes")
	int32 CountOut(int32 Kind) const;

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 NumPeople = 24, MostWalking = 8, NumThings = 5; // things: three in the world, two carried

	enum EKind : uint8
	{
		None,
		Balcony,
		Leaves,
		Returns
	};
	enum EDoing : uint8
	{
		Looks,
		Coffee,
		Waters,
		Washing
	};

	// the balconies of one bay, one above the other
	struct FColumn
	{
		FVector Foot = FVector::ZeroVector; // on the wall in the middle of the bay, first floor (cm)
		FVector Out = FVector::ForwardVector;
		float Rail = 106.f, Rise = 300.f; // cm: top of the railing from the floor, floor to floor
		int32 Floors = 0, First = 0;	  // First: household of the lowest one
	};
	// the entrance of a building, with the way to the sidewalk
	struct FDoor
	{
		FVector Way[3];		  // behind the door, in front of it, on the sidewalk (cm)
		FVector Ends[2];	  // along the sidewalk, one way and the other
		int32 First = 0, Num = 0; // households
	};
	struct FTask
	{
		EKind Kind = None;
		int32 Home = 0, Site = 0, Floor = 0; // Site: of Columns or Doors
		double Far = 0.0;
		int32 Key() const { return Home * 4 + int32(Kind); }
	};
	struct FGuest
	{
		FTask Task;
		EDoing Doing = Looks;
		FVector Points[4];
		float S = 0.f, Length = 0.f, Speed = 130.f; // cm along the points
		float Yaw = 0.f, Final = 0.f, Turned = 0.f, Since = 0.f;
		bool bBack = false, bInside = false; // going in from the balcony; gone in, what they left is still seen
		bool bBag = false;
	};

	TArray<FColumn> Columns;
	TArray<FDoor> Doors;
	TMap<FIntPoint, TArray<int32>> ColumnCells, DoorCells;

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Places;
	UPROPERTY()
	TArray<FWalkingBody> People;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Things; // NumThings for each of them
	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;
	UPROPERTY()
	TObjectPtr<UStaticMesh> Cube;
	UPROPERTY()
	TObjectPtr<UStaticMesh> Cylinder;

	TArray<FGuest> Guests; // one for each of People
	float NextLook = 0.f, Clock = 0.f, SeenHour = -1.f;
	int32 SeenDay = -1;
	FVector SeenEye = FVector::ZeroVector;

	void ReadHomes();
	void FindWays(const FSantaRitaData& Data, const FSantaRitaData& Scatter, const TArray<FVector2D>& At, const TArray<FVector2D>& Out);

	// the day of a household: false when nobody goes out
	bool Plan(int32 Home, const FCityDay& Day, float& Leave, float& Back) const;
	bool IsHome(int32 Home, const FCityDay& Day, float Hour) const;
	float Mood() const; // share of the households on the balcony now
	bool IsOnBalcony(int32 Home, float Share) const;
	// how far along their way who left or came back at Start is now; false: not on the way
	bool IsUnderWay(int32 Home, EKind Kind, float& S) const;
	float SpeedOf(int32 Home) const;
	void Route(const FTask& Task, FVector (&Points)[4]) const;

	bool CanSee(const FVector& Eye, const FVector& Ahead, const FVector& Feet) const;
	void Look(const FVector& Me, const FVector& Eye, const FVector& Ahead);
	void Place(int32 Who, const FTask& Task, float S);
	void Release(int32 Who);
	void Give(int32 Who, int32 Slot, UStaticMesh* Mesh, const TCHAR* Material, USceneComponent* To, const FVector& At, const FRotator& Turn, const FVector& Scale);
	void Move(int32 Who, const FVector& Me, const FVector& Eye, const FVector& Ahead, float DeltaSeconds);
	void Pose(int32 Who, const FVector& Me, float DeltaSeconds);
};
