// The player on foot: out of the car with E, walk with WASD, run with Shift, jump with Space, look with the mouse, E next
// to a car to take it (see ANeonTorinoPlayerController::UseVehicle). Keys are read directly, without input assets.
// Invented details: looks like the passer-by with the backpack (SM_Person_C); speeds 1.9 and 5.4 m/s.
#pragma once

#include "CoreMinimal.h"
#include "City/WalkingBody.h"
#include "GameFramework/Character.h"
#include "OnFootPlayer.generated.h"

class UCameraComponent;
class USpringArmComponent;

UCLASS()
class AOnFootPlayer : public ACharacter
{
	GENERATED_BODY()

public:
	AOnFootPlayer();

	virtual void Tick(float DeltaSeconds) override;

	float Energy = 0.f; // seconds of faster running left (Player/CityActivities: something to eat)

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USpringArmComponent> Arm;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY()
	FWalkingBody Body;

	float Walked = 0.f;
	float Amount = 0.f;
};
