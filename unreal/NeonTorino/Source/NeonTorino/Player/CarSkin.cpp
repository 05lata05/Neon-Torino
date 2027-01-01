#include "CarSkin.h"

#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Transit/CarModels.h"
#include "WheeledVehiclePawn.h"

UCarSkin::UCarSkin()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UCarSkin::Wear(int32 Model, UMaterialInterface* Paint)
{
	AWheeledVehiclePawn* Vehicle = Cast<AWheeledVehiclePawn>(GetOwner());
	UStaticMesh* BodyMesh = CarModels::LoadBody(Model);
	UStaticMesh* WheelMesh = CarModels::LoadWheel();
	if (!Vehicle || !BodyMesh || !WheelMesh || !Wheels.IsEmpty())
	{
		return;
	}
	// everything the template draws (body, doors, wheels of its Blueprint) disappears; its collision and physics stay
	TArray<UMeshComponent*> Old;
	Vehicle->GetComponents<UMeshComponent>(Old);
	for (UMeshComponent* Mesh : Old)
	{
		Mesh->SetVisibility(false, false);
	}
	const FCarModel& Car = CarModels::Get(Model);
	auto Part = [Vehicle](UStaticMesh* Mesh, const FVector& At)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Vehicle);
		C->SetupAttachment(Vehicle->GetMesh());
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRelativeLocation(At);
		C->RegisterComponent();
		return C;
	};
	Body = Part(BodyMesh, FVector::ZeroVector);
	Body->SetCustomPrimitiveDataFloat(0, 1.f); // lights on (CarOn in unreal/scripts/weather_materials.py)
	if (Paint)
	{
		Body->SetMaterial(0, Paint); // art/ASSETS.md: the paint is the first slot
	}
	if (UStaticMesh* Glass = CarModels::LoadGlass(Model))
	{
		Part(Glass, FVector::ZeroVector);
	}
	Worn = Model;
	PaintPath = Paint ? Paint->GetPathName() : FString();
	Radius = Car.WheelRadius;
	for (int32 k = 0; k < 4; ++k)
	{
		UStaticMeshComponent* Wheel = Part(WheelMesh, FVector(k < 2 ? Car.FrontAxle : Car.RearAxle, (k % 2 ? 1.f : -1.f) * Car.HalfTrack, Car.WheelRadius));
		Wheel->SetRelativeScale3D(FVector(Radius / 30.f, 1.f, Radius / 30.f));
		Wheels.Add(Wheel);
	}
}

void UCarSkin::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AWheeledVehiclePawn* Vehicle = Cast<AWheeledVehiclePawn>(GetOwner());
	UChaosVehicleMovementComponent* Movement = Vehicle ? Vehicle->GetVehicleMovementComponent() : nullptr;
	if (!Movement || Wheels.IsEmpty())
	{
		return;
	}
	Spin = FMath::Fmod(Spin + FMath::RadiansToDegrees(Movement->GetForwardSpeed() * DeltaTime / Radius), 360.f);
	Steer = FMath::FInterpTo(Steer, Movement->GetSteeringInput() * 32.f, DeltaTime, 8.f);
	for (int32 k = 0; k < Wheels.Num(); ++k)
	{
		// the outside of the model is towards +Y: the wheels on the left are turned round, and roll the other way
		const bool bLeft = k % 2 == 0;
		const FQuat Roll(FVector::RightVector, FMath::DegreesToRadians(bLeft ? -Spin : Spin));
		const FQuat Side(FVector::UpVector, FMath::DegreesToRadians((bLeft ? 180.f : 0.f) + (k < 2 ? Steer : 0.f)));
		Wheels[k]->SetRelativeRotation(Side * Roll);
	}
}
