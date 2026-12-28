// The jobs, the reason to drive around. Up to four wait on the streets near the player, each under its own beam of light:
//   yellow  a parcel to take to another street in time
//   white   a passenger who wants a lift: stop next to them; the fare drops when the car is knocked about
//   red     a street race through eight gates in a ring, against three other cars (Player/RaceRivals): the first three are paid
//   violet  the heist: three guarded crates to pick up in the car, the police angrier at each one, then a hideout that
//           only opens once they have lost the player; an arrest ends it
// A knocked about car also gets a green beam: a mechanic (invented, no real workshop) who mends it for money, or for nothing
// when the pocket is empty. Long slides are paid too (Player/CarHandling measures them).
// The way to the next place follows the real roads (City/RoadRoute) and is drawn on the map by Player/StreetHud. Money,
// jobs done and best medals are kept between games.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand.
//
// Real data: the streets, their names and directions (OpenStreetMap road graph). Invented details: everything else. The
// places are points of streets, not shops: no real business is involved (docs/REALISM.md); the passengers are nobody,
// the crates stand on the street and belong to nobody real.
// Rewards follow the browser game's rules (MISSIONS in src/config.js): a base plus an amount per metre, now by road.
#pragma once

#include "CoreMinimal.h"
#include "City/RoadRoute.h"
#include "City/WalkingBody.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "DeliverySystem.generated.h"

class ARaceRivals;
class UStaticMeshComponent;

UENUM()
enum class EJob : uint8
{
	Parcel,
	Taxi,
	Race,
	Heist,
	Count UMETA(Hidden)
};

UCLASS()
class UNeonTorinoSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	int32 Money = 0;

	UPROPERTY()
	int32 Deliveries = 0;

	UPROPERTY()
	int32 Fares = 0;

	UPROPERTY()
	int32 Golds = 0;
};

// a job waiting on a street
struct FJobOffer
{
	bool bThere = false;
	FVector2D P = FVector2D::ZeroVector;
	FString Street;
	float Pause = 3.f; // seconds before looking for the next one
};

UCLASS()
class ADeliverySystem : public AActor
{
	GENERATED_BODY()

public:
	ADeliverySystem();

	virtual void Tick(float DeltaSeconds) override;

	// a fine: never below zero
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Jobs")
	void Pay(int32 Euros);
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Deliveries")
	void Earn(int32 Euros);
	// caught by the police: the fine, and the end of a heist
	void Arrested(int32 Euros);

	// for the HUD
	bool IsUnderWay() const { return bUnderWay; }
	EJob GetJob() const { return Job; }
	const FJobOffer& GetOffer(EJob Kind) const { return Offers[int32(Kind)]; }
	FVector2D GetMarker() const { return Marker; }     // where to go now
	const FString& GetStreet() const { return Street; } // its street
	const TArray<FVector2D>& GetWay() const { return Way; } // the road to it, from the player
	float GetTimeLeft() const { return TimeLeft; }
	float GetTime() const { return Time; }
	int32 GetReward() const { return Reward; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Jobs")
	int32 GetMoney() const { return Money; }
	int32 GetGate() const { return Gate; }
	int32 GetNumGates() const { return Gates.Num(); }
	int32 GetMedal() const { return Medal; } // 3 gold, 2 silver, 1 bronze, 0 last: of the last race, or the place held now
	bool IsFollowed() const { return bFollowed; } // at the hideout with the police behind
	const ARaceRivals* GetRivals() const { return Rivals; }
	// result of the last job, shown for a few seconds: 0 none, 1 paid, -1 too late
	int32 GetLastResult() const { return ResultTime > 0.f ? LastResult : 0; }
	static FLinearColor ColourOf(EJob Kind);
	bool IsMechanicThere() const { return bMechanic; }
	FVector2D GetMechanic() const { return Mechanic; }
	const FString& GetMechanicStreet() const { return MechanicStreet; }
	int32 GetRepairPrice() const { return RepairPrice; }
	// what was just paid (repair, below zero) or won (slide), shown for a few seconds; 0: nothing
	int32 GetExtra() const { return ExtraTime > 0.f ? Extra : 0; }
	// metres of the jump that was paid; 0: it was not a jump
	float GetJump() const { return ExtraTime > 0.f ? Jump : 0.f; }
	bool WasRepaired() const { return ExtraTime > 0.f && bRepaired; }
	static FLinearColor MechanicColour() { return FLinearColor(0.2f, 1.f, 0.35f); }

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float MechanicFrom = 75.f; // health under which the mechanic turns up
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float RepairPerPoint = 1.2f; // euros

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float MarkerRadius = 550.f; // cm

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	int32 ParcelBase = 40; // euros
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float ParcelPerMetre = 0.09f;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float ParcelSpeed = 9.f; // m/s by road, for the time limit
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float ParcelMargin = 25.f; // seconds

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	int32 FareBase = 25;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float FarePerMetre = 0.12f;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float FareSpeed = 8.f;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float FareMargin = 35.f;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float FarePerDamage = 0.02f; // part of the fare lost for every point of the car's health

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	int32 RacePrize = 150; // bronze; silver twice as much, gold four times
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float FirstSpeed = 14.5f; // m/s by road, on average: how fast the three others drive
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float SecondSpeed = 13.f;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float ThirdSpeed = 11.5f;
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	float LostSpeed = 7.f; // slower than this, the race is lost

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Jobs")
	int32 CratePrize = 500; // euros for each of the three crates of a heist

protected:
	virtual void BeginPlay() override;

private:
	struct FPlace
	{
		FVector2D P;
		FString Street;
	};
	static constexpr int32 Kinds = int32(EJob::Count);

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere)
	TArray<TObjectPtr<UStaticMeshComponent>> Beams; // one for each kind of job; the one under way uses its own; the last is the mechanic's

	// who waits for a lift
	UPROPERTY()
	TObjectPtr<USceneComponent> Feet;

	UPROPERTY()
	FWalkingBody Passenger;

	TArray<FPlace> Places;
	FRoadRoute Roads;
	FRandomStream Random;
	FJobOffer Offers[Kinds];
	bool bUnderWay = false;
	EJob Job = EJob::Parcel;
	FVector2D Marker = FVector2D::ZeroVector;
	FString Street;
	TArray<FVector2D> Way;
	TArray<FPlace> Gates;
	float RaceLength = 0.f; // m
	TArray<FVector2D> RaceWay; // through every gate
	TArray<float> ToFinish;    // cm by road from each gate

	UPROPERTY()
	TObjectPtr<ARaceRivals> Rivals;

	float TimeLeft = 0.f, Time = 0.f, ResultTime = 0.f, NextWay = 0.f, HealthThen = 100.f, SeeOff = 0.f;
	bool bMechanic = false, bRepaired = false, bFollowed = false;
	FVector2D Mechanic = FVector2D::ZeroVector;
	FString MechanicStreet;
	float ExtraTime = 0.f, MechanicPause = 0.f;
	int32 RepairPrice = 0, Extra = 0;
	float Jump = 0.f;
	int32 Reward = 0, FullFare = 0, Gate = 0, Medal = 0, Money = 0, Deliveries = 0, Fares = 0, Golds = 0, LastResult = 0;

	// a place between Min and Max cm from P, on another street than Not
	const FPlace* Choose(const FVector2D& P, double Min, double Max, const FString& Not);
	void Offer(EJob Kind, const FVector2D& P);
	void Start(EJob Kind, const FVector2D& P, const class ANeonTorinoPawn* Car);
	bool MakeRace(const FVector2D& P);
	bool MakeHeist(const FVector2D& P);
	void End(bool bDone);
	void GoTo(const FPlace& Place);
	void ShowBeam(EJob Kind, const FVector2D& P, bool bShow);
	void ShowPassenger(const FVector2D& P);
	void MindTheCar(float Dt, const FVector2D& P, const class ANeonTorinoPawn* Car, bool bStill);
	void Save() const;
};
