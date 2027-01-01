// Who sits in the rooms of the schools, of the Teatro Ragazzi, of the offices in the Riberi hospital and of the CRAL: pupils and
// teachers during lessons, children at play and at lunch, readers in the libraries, clerks and those who wait in front of them.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. Whose each chair is comes from art/tools/rooms.py (WHO) through
// unreal/import/santa_rita_scatter.json; who is there is a function of day, hour, chair and room (City/CityCalendar), so the same pupil
// has the same desk every day, and nothing is saved. A fixed number of people is lent to the rooms nearest to the player, whole rooms first; nobody comes or
// goes while the player is looking at them, unless the hour is changed. Nobody here can be hurt: they are no target for the weapons, which
// stay in the pocket in these buildings (Player/Weaponry).
//
// Real data: kind and level of the schools (OpenStreetMap); lessons are held on the days of City/CityCalendar.
// Invented details: the timetables, who is absent, which rooms are in use, what they say, the hours of the offices,
// and one pupil with a beard, always at the same desk of the Casalegno primary school (a joke: there is only one in the city).
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RoomPeople.generated.h"

class ACityWeather;

UCLASS()
class ARoomPeople : public AActor
{
	GENERATED_BODY()

public:
	ARoomPeople();
	virtual void Tick(float DeltaSeconds) override;

	// key G: a teacher or a clerk in front of the player answers
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Rooms")
	bool Talk();
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Rooms")
	FString GetWords(bool bItalian) const;

	// is the player in one of these buildings? (within a few metres of a chair, on the same floor)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Rooms")
	bool IsInside() const { return bInside; }

	// for the tests: people shown now; chairs known; chairs of a kind (0: all) taken in the whole city at this hour of today
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Rooms")
	int32 GetShown() const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Rooms")
	int32 CountTaken(int32 Kind) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Rooms")
	FTransform GetJoke() const { return Seats.IsValidIndex(Joke) ? FTransform(FRotator(0.f, Seats[Joke].Yaw, 0.f), Seats[Joke].At) : FTransform::Identity; }

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 NumShown = 90, NumPupils = 74; // three classes; child bodies, kept apart from the others
	static constexpr int32 NumPeople = NumShown + NumPupils;

	struct FSeat
	{
		FVector At = FVector::ZeroVector; // on the floor, cm
		float Yaw = 0.f, Seat = 44.f;	  // cm from the floor
		int32 Role = 0, Stage = 0, Room = 0;
	};
	TArray<FSeat> Seats;
	TMap<FIntPoint, TArray<int32>> Cells;
	TSet<int32> Canteens; // numbers of the buildings that have one

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Places;

	UPROPERTY()
	TArray<FWalkingBody> People;

	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	TArray<int32> Sitting; // the chair of each of them, or INDEX_NONE
	TArray<float> Turned;  // degrees, towards the player
	float NextLook = 0.f, Clock = 0.f, SeenHour = -1.f, SaidUntil = -1.f, GreetedAt = -1000.f;
	int32 Joke = INDEX_NONE; // the chair of the pupil with the beard
	int32 SeenDay = -1, Facing = INDEX_NONE, Spoken = 0, Greeted = INDEX_NONE;
	FVector SeenEye = FVector::ZeroVector;
	bool bInside = false;
	FString SaidItalian, SaidEnglish;

	static bool IsYoung(const FSeat& Seat);
	bool IsSmall(int32 Index) const; // one of the child models sits there
	bool IsTaken(int32 Index) const;
	bool CanSee(const FVector& Eye, const FVector& Ahead, int32 Index) const;
	void Look(const FVector& Me, const FVector& Eye, const FVector& Ahead);
	void Place(int32 Who, int32 Index);
	void Pose(int32 Who, const FVector& Me, float DeltaSeconds);
};
