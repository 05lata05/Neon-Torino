// How each model of car of Transit/CarModels drives and how often it is seen: one line a car in
// unreal/NeonTorino/Config/DefaultGame.ini, section [/Script/NeonTorino.CarSpecs]. Change the numbers there, no compiling needed.
// Player/CarHandling puts them on the vehicle; the traffic and tools/street_scene.py take from here which cars are in the streets.
//
// Real data: weight, driven wheels, top speed of the class each car stands for (sources in art/refs/README.md). Invented details:
// engines stronger than the real ones, grip, brakes and steering, tuned to be fun: the ini says which is which.
#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "CarSpecs.generated.h"

UENUM()
enum class ECarDrive : uint8
{
	Rear,
	Front,
	All
};

USTRUCT()
struct FCarSpec
{
	GENERATED_BODY()

	UPROPERTY()
	FString Name; // SM_Car_…, as in Transit/CarModels
	UPROPERTY()
	FString It; // what the player reads
	UPROPERTY()
	FString En;
	UPROPERTY()
	float Mass = 0.f; // kg; 0: the vehicle's own
	UPROPERTY()
	float Torque = 420.f; // Nm of the engine
	UPROPERTY()
	float TopSpeed = 0.f; // km/h; 0: whatever the engine reaches
	UPROPERTY()
	ECarDrive Drive = ECarDrive::Rear;
	UPROPERTY()
	float Grip = 1.f; // times GripFront and GripRear of CarHandling
	UPROPERTY()
	float Brakes = 1.f; // times the brakes of CarHandling
	UPROPERTY()
	float Lock = 0.f; // degrees of the front wheels; 0: the vehicle's own
	UPROPERTY()
	float Steering = 1.f; // times SteerIn of CarHandling: how quickly it turns in
	UPROPERTY()
	float Grass = 1.f; // times the grip on grass
	UPROPERTY()
	float Traffic = 0.f; // how often it is seen in the streets, against the others
};

UCLASS(Config = Game)
class UCarSpecs : public UObject
{
	GENERATED_BODY()

public:
	UPROPERTY(Config)
	TArray<FCarSpec> Cars;

	// of a model of CarModels; a plain one if the ini has no line for it
	static const FCarSpec& Of(int32 Model);
	// a model for the streets; Unit: 0..1, drawn by the caller
	static int32 Pick(float Unit);
};
