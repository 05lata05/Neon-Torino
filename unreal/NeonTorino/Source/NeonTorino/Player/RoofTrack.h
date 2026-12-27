// The lap on the roof of the Lingotto: driving over the white line starts the clock, a whole lap (1,030 m, either way round) stops it and starts the
// next. Three prizes by time, each paid once; the best time is kept between games. Made by Transit/TransitSubsystem in the SantaRita level.
//
// Real: place and measures of the track (art/refs/Lingotto/STUDY.md). Invented: that one may drive there, the line, times and prizes.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "RoofTrack.generated.h"

UCLASS()
class UNeonTorinoRoofTrack : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	float Best = 0.f; // seconds
	UPROPERTY()
	int32 Medals = 0; // 1 bronze, 2 silver, 3 gold
};

UCLASS()
class ARoofTrack : public AActor
{
	GENERATED_BODY()

public:
	ARoofTrack();
	virtual void Tick(float DeltaSeconds) override;

	// what to write, in the language of the player; empty: nothing
	FString GetWords(bool bItalian) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Roof track")
	bool IsTiming() const { return Clock >= 0.f; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Roof track")
	float GetBest() const { return Best; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Roof track")
	float GetLast() const { return Last; }
	// for the tests: the middle of the track, metres from the line towards the north head (cm), and the way
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Roof track")
	FTransform GetPoint(float Metres) const;

protected:
	virtual void BeginPlay() override;

private:
	float Clock = -1.f, Best = 0.f, Last = 0.f, Gone = 0.f, Before = 0.f, SayTime = 0.f;
	int32 Medals = 0, Prize = 0;
	bool bOn = false;

	void Finish();
};
