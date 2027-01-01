// How the player's car drives, on top of Unreal's vehicle (ANeonTorinoPawn): weight and engine of a city car, tyres that hold
// less on wet road, grass, kerbs and along the tram rails (which also knock when one goes over them), steering that softens with speed, a handbrake that lets the tail go, a view that widens
// when one goes fast, turns with the mouse and has four places (C); every model of car has its own weight, engine, driven wheels, brakes, grip and steering (Player/CarSpecs), and crashes damage it: the engine
// loses power and smokes (Player/CarSmoke), never dies; the metal is dented and the glass cracks (Player/CarDents). Another car is the only repair. All the numbers are in unreal/NeonTorino/Config/DefaultGame.ini, section [/Script/NeonTorino.CarHandling]:
// change them there, no compiling needed. Made by the pawn itself in the SantaRita level.
//
// Invented details: the numbers, chosen on a flat test track and in the streets of Santa Rita, not those of a real car.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CarSpecs.h"
#include "CarHandling.generated.h"

class ACityWeather;
class ANeonTorinoPawn;
class UChaosWheeledVehicleMovementComponent;
class UStaticMeshComponent;
class ATramNetwork;
class ACityAudio;

UCLASS(Config = Game)
class UCarHandling : public UActorComponent
{
	GENERATED_BODY()

public:
	UCarHandling();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// what the player asks for, -1..1; the wheels follow
	void Steer(float Value) { Asked = Value; }
	void Handbrake(bool bOn) { bHandbrake = bOn; }
	// drives like a model of Transit/CarModels: its line of Player/CarSpecs. To be called when the car appears, standing still
	void Be(int32 Model);
	// 0..100
	float GetHealth() const { return Health; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Car")
	void SetHealth(float Value);
	void Repair() { SetHealth(100.f); }
	// a slide under way: seconds it has lasted and what it is worth so far; TakeDrift gives the prize of one that has just ended
	float GetDriftTime() const { return DriftTime; }
	float GetDrift() const { return Drift; }
	int32 TakeDrift();
	// a jump that has just ended well: its length in metres and where it began; 0: none
	float TakeJump(FVector& From);
	float GetAirTime() const { return AirTime; }
	// the car has been put somewhere else: the change of speed is not a crash
	void Forget()
	{
		bKnown = false;
		AirTime = LandedFor = 0.f;
	}
	// C: behind, far, near, from the bonnet
	void NextView();

	UPROPERTY(Config)
	float EngineTorque = 420.f; // Nm
	UPROPERTY(Config)
	float Drag = 0.4f;
	UPROPERTY(Config)
	float Downforce = 0.3f;
	UPROPERTY(Config)
	float BrakeTorqueFront = 2600.f; // Nm for each wheel
	UPROPERTY(Config)
	float BrakeTorqueRear = 1500.f;
	UPROPERTY(Config)
	float HandbrakeTorque = 4500.f;

	UPROPERTY(Config)
	float GripFront = 2.6f;
	UPROPERTY(Config)
	float GripRear = 2.8f;
	UPROPERTY(Config)
	float GripWet = 0.7f; // times the grip when the road is wet
	UPROPERTY(Config)
	float GripGrass = 0.6f;
	UPROPERTY(Config)
	float GripGrassWet = 0.42f;
	UPROPERTY(Config)
	float GripHandbrake = 0.5f; // rear wheels, handbrake on
	UPROPERTY(Config)
	float GrassDrag = 0.5f; // slowing on grass, 1/s
	UPROPERTY(Config)
	float GripRail = 0.75f; // times the grip of a tyre that runs along a tram rail
	UPROPERTY(Config)
	float GripRailWet = 0.45f;
	UPROPERTY(Config)
	float RailKnock = 26.f; // cm/s given to the corner of the car by a rail crossed at 50 km/h

	UPROPERTY(Config)
	float SteerFastSpeed = 110.f; // km/h at which the steering is softest
	UPROPERTY(Config)
	float SteerFast = 0.3f; // part of the lock left at that speed
	UPROPERTY(Config)
	float SteerIn = 3.2f; // full locks a second, turning in
	UPROPERTY(Config)
	float SteerOut = 6.f; // going back

	UPROPERTY(Config)
	float CrashFrom = 2.5f; // m/s lost at once: less than this does no harm
	UPROPERTY(Config)
	float CrashHarm = 3.5f; // health lost for every m/s more

	UPROPERTY(Config)
	float ViewDistance = 690.f; // cm from the car to the camera behind it
	UPROPERTY(Config)
	float ViewHeight = 230.f; // over the road, before the pitch is added
	UPROPERTY(Config)
	float ViewPitch = -9.f; // degrees: from above, so that the road shows over the roof
	UPROPERTY(Config)
	float MouseSpeed = 1.6f; // degrees for each step of the mouse
	UPROPERTY(Config)
	float ViewSlow = 90.f; // degrees
	UPROPERTY(Config)
	float ViewFast = 104.f; // at 130 km/h

protected:
	virtual void BeginPlay() override;

private:
	// grip of what is under a wheel, 1: dry asphalt
	float GripUnder(const FVector& Wheel, bool& bGrass) const;

	UPROPERTY()
	TObjectPtr<ANeonTorinoPawn> Car;
	UPROPERTY()
	TObjectPtr<UChaosWheeledVehicleMovementComponent> Move;
	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	float Asked = 0.f, Wheel = 0.f, View = 90.f;
	float LookYaw = 0.f, LookPitch = 0.f, LookedFor = 10.f; // where the player looks, seconds since the mouse moved
	int32 Mode = 0;
	float Behind = 690.f; // cm, how far the view would like to be; walls shorten it
	void Look(float Dt, float Kmh);
	float RoomBehind(const FVector& From, const FVector& To) const;
	bool bHandbrake = false, bKnown = false;
	FCarSpec Spec; // of this model
	float OwnMass = 0.f; // of the vehicle the game starts with
	float Power = 1.f, Hold = 1.f, Torque = -1.f; // engine left near the top speed; grip; what the engine has been given
	float Drift = 0.f, DriftTime = 0.f, DriftPause = 0.f; // points, seconds sideways, seconds straight again
	int32 DriftPrize = 0;
	float AirTime = 0.f, LandedFor = 0.f, JumpMetres = 0.f; // seconds with no wheel on the ground, seconds back on it, metres
	FVector TookOff = FVector::ZeroVector, JumpEnd = FVector::ZeroVector;
	bool bLanded = false;
	void Jump(float Dt);
	void Shake(float Strength, float Seconds) const; // the controller in the player's hands
	float Health = 100.f, NextPuff = 0.f, NextTyre = 0.f;
	FVector Before = FVector::ZeroVector; // speed at the last tick
	FBox Struck(const FVector& Push) const; // where the car touches what has just thrown it back; not valid: nothing found
	TArray<UStaticMeshComponent*> Shell() const; // the body that is seen; the car the game starts with has its glass apart
	void Crash(float Dt);
	void Slide(float Dt);
	bool OnGround() const; // any wheel
	void Smoke(float Dt);
	void SetUp(); // brakes, drag, lock: lost every time the vehicle is made again
	void SetEngine();
	float Grip[4] = {-1.f, -1.f, -1.f, -1.f};
	// tram rails: what they leave of the grip of wheel k; knocks the car when it goes over one
	float Rail(int32 k, const FVector& Ground, float Kmh);
	UPROPERTY()
	TObjectPtr<ATramNetwork> Trams;
	UPROPERTY()
	TObjectPtr<ACityAudio> Audio;
	FVector2D WheelWas[4];
	bool bWheelKnown[4] = {false, false, false, false};
};
