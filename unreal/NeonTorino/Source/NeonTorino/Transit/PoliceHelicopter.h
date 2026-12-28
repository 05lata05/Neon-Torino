// The police from above, and the blue lights of the cars. From four stars a helicopter comes and circles over the player with its
// searchlight: as long as it sees them the police do not lose track (Transit/CityTraffic). A roof hides from it, and after a while it has
// to go and refuel. The nearest police cars flash blue on the walls and the street.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. Models: SM_Police_Helicopter, _Rotor, _Tail (art/ASSETS.md, A6).
// Rules from our browser game (src/entities/heli.js); invented details: height, speed, how long it stays.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PoliceHelicopter.generated.h"

class ACityTraffic;
class ACityWeather;
class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;

UCLASS()
class APoliceHelicopter : public AActor
{
	GENERATED_BODY()

public:
	APoliceHelicopter();

	virtual void Tick(float DeltaSeconds) override;

	// for the HUD, the sound and the tests
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Police")
	bool IsThere() const { return State != EState::Away; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Police")
	bool Sees() const { return bSees; }
	FString GetWords(bool bItalian) const;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Police")
	int32 FromLevel = 4; // stars

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Police")
	float Height = 4200.f; // cm

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Police")
	float Fuel = 70.f, Refuel = 45.f; // seconds over the player, seconds away

private:
	enum class EState : uint8 { Away, Follows, Leaves } State = EState::Away;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Rotor;
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Tail;
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USpotLightComponent> Beam;
	UPROPERTY(VisibleAnywhere)
	TArray<TObjectPtr<UPointLightComponent>> Flashers; // two for each of the nearest cars

	UPROPERTY()
	TObjectPtr<ACityTraffic> Traffic;
	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	FVector Speed = FVector::ZeroVector, Aim = FVector::ZeroVector;
	float Angle = 0.f, Turned = 0.f, Time = 0.f, Wait = 0.f, NextLook = 0.f;
	bool bSees = false;

	void Show(bool bOn);
	void Flash(const FVector& Eye);
};
