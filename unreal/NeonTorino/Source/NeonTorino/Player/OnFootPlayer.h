// The player on foot: out of the car with E, walk with WASD, run with Shift, jump with Space, look with the mouse, E next
// to a car to take it (see ANeonTorinoPlayerController::UseVehicle). Keys are read directly, without input assets.
// Health (0-100, kept by the controller while driving): a car that runs into the player and falls of more than some 4 m take from it, a
// kebab gives half of it back, it comes back slowly by itself. At zero the player faints and wakes up in front of the Santuario.
// Invented details: looks like the passer-by with the backpack (SM_Person_C); speeds 1.9 and 5.4 m/s; how much a
// blow hurts, the bill of 200 euros and the place where one wakes up.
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
	virtual void Landed(const FHitResult& Hit) override;

	// takes from the health and throws the player (cm/s); bShot: the vest takes four fifths, while it lasts
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|On foot")
	void Harm(float Points, FVector Push, bool bShot = false);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|On foot")
	void Heal(float Points);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|On foot")
	float GetHealth() const;

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|On foot")
	bool HasFainted() const { return Down >= 0.f; }

	// what the hands do (Player/Weaponry)
	bool bAim = false;                        // the camera comes close, the body turns with it
	float FaceFor = 0.f;                      // seconds the body still looks where the camera does
	bool bRaise[2] = {false, false};          // right arm, left arm: held as Raise says instead of swinging
	FRotator Raise[2] = {FRotator::ZeroRotator, FRotator::ZeroRotator};
	float Bend[2] = {0.f, 0.f};               // of the elbows
	const FWalkingBody& GetBody() const { return Body; }

	// standing in a bus or a tram (Transit/CityTraffic, GttTram): At on its floor (cm), seen with the eyes of the player, who can walk
	// along the aisle, from Back to Front
	void Board(USceneComponent* Bus, const FVector& At, float Back, float Front);
	void Alight(const FVector& To, float Yaw);
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|On foot")
	bool IsRiding() const { return bRiding; }
	FVector GetPlace() const { return Aboard; } // in the bus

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

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Pose; // lies down when the player faints

	TMap<TWeakObjectPtr<UPrimitiveComponent>, FVector> Near; // where the vehicles around were in the last frame

	UPROPERTY()
	TObjectPtr<USceneComponent> Carrier;
	FVector Aboard = FVector::ZeroVector;
	float CarrierYaw = 0.f, AisleBack = 0.f, AisleFront = 0.f;
	bool bRiding = false;
	void Stand(float DeltaSeconds);

	float Down = -1.f; // seconds since the player fainted
	float SinceHarm = 100.f;

	void MindTheCars(float DeltaSeconds);
	void WakeUp();

	float Walked = 0.f;
	float Amount = 0.f;
};
