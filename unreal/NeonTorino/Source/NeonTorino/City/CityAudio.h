// Plays the sounds of the game (City/CitySound.h): looks at the player's car, the rain, the clock, the nearest tram and police
// car, and tells the sound what to do. Spawned automatically in the SantaRita level by UTransitSubsystem.
// Keys (NeonTorinoPlayerController): R changes the radio of the car, V sound on or off.
//
// Invented details: see City/CitySound.h; birds sing by day when it does not rain; the bells of the Santuario strike the
// hours from 7 to 22 and are heard up to 700 m away.
#pragma once

#include "CoreMinimal.h"
#include "City/CitySound.h"
#include "Components/SynthComponent.h"
#include "GameFramework/Actor.h"
#include "CityAudio.generated.h"

class ACityTraffic;
class ACityWeather;

UCLASS()
class UCitySynth : public USynthComponent
{
	GENERATED_BODY()

public:
	UCitySynth(const FObjectInitializer& ObjectInitializer);

	FCitySound Sound;

protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;
};

UCLASS()
class ACityAudio : public AActor
{
	GENERATED_BODY()

public:
	ACityAudio();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Sound")
	float Volume = 0.8f;

	void Shot(float Loud);  // 0..1, a gun (Player/Weaponry)
	void Thump(float Loud); // 0..1, a blow
	void NextRadio();
	void ToggleSound();
	bool IsSoundOn() const { return bOn; }
	FString GetRadioName() const; // empty: off
	// name of the radio to show, for a few seconds after a change; empty: nothing to show
	FString GetRadioShown() const;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCitySynth> Synth;

	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	UPROPERTY()
	TObjectPtr<ACityTraffic> Traffic;

	int32 Radio = 1;
	bool bOn = true;
	float ShowRadio = 0.f; // seconds
	int32 LastHour = -1;
	float Walked = 0.f;    // cm since the last step
	FVector LastVelocity = FVector::ZeroVector;
	TWeakObjectPtr<APawn> LastPawn;
	FVector Church = FVector::ZeroVector; // the Santuario
	TMap<TWeakObjectPtr<AActor>, FVector> Trams; // where they were
};
