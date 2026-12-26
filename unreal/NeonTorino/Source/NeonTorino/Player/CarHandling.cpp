#include "CarHandling.h"

#include "Camera/CameraComponent.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "City/CityWeather.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "NeonTorinoPawn.h"

UCarHandling::UCarHandling()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UCarHandling::BeginPlay()
{
	Super::BeginPlay();
	Car = Cast<ANeonTorinoPawn>(GetOwner());
	Move = Car ? Car->GetChaosVehicleMovement() : nullptr;
	if (!Move)
	{
		SetComponentTickEnabled(false);
		return;
	}
	Move->SetMaxEngineTorque(EngineTorque);
	Move->SetDragCoefficient(Drag);
	Move->SetDownforceCoefficient(Downforce);
	for (int32 k = 0; k < Move->GetNumWheels(); ++k)
	{
		Move->SetWheelMaxBrakeTorque(k, k < 2 ? BrakeTorqueFront : BrakeTorqueRear);
		Move->SetABSEnabled(k, true);
		if (k >= 2)
		{
			Move->SetWheelHandbrakeTorque(k, HandbrakeTorque);
		}
	}
	View = ViewSlow;
}

float UCarHandling::GripUnder(const FVector& At, bool& bGrass) const
{
	bGrass = false;
	const float Wet = Weather ? Weather->GetWet() : 0.f;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TyreGround), true, Car); // the triangle, for its material
	Params.bReturnFaceIndex = true;
	if (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 30.f), At - FVector(0, 0, 90.f), ECC_Visibility, Params) && Hit.GetComponent())
	{
		int32 Section = 0;
		const UMaterialInterface* Material = Hit.GetComponent()->GetMaterialFromCollisionFaceIndex(Hit.FaceIndex, Section);
		const FString Name = Material ? Material->GetName() : FString();
		bGrass = Name.Contains(TEXT("Grass")) || Name.Contains(TEXT("Pitch")) || Name.EndsWith(TEXT("Ground"));
	}
	return bGrass ? FMath::Lerp(GripGrass, GripGrassWet, Wet) : FMath::Lerp(1.f, GripWet, Wet);
}

void UCarHandling::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	if (!Weather)
	{
		TActorIterator<ACityWeather> It(GetWorld());
		Weather = It ? *It : nullptr;
	}
	const float Kmh = float(Car->GetVelocity().Size()) * 0.036f;

	// steering: a key is all or nothing, the hands are not; less lock the faster one goes
	const float Soft = FMath::Lerp(1.f, SteerFast, FMath::Clamp((Kmh - 15.f) / FMath::Max(1.f, SteerFastSpeed - 15.f), 0.f, 1.f));
	const bool bBack = FMath::Abs(Asked) < FMath::Abs(Wheel) || Asked * Wheel < 0.f;
	Wheel = FMath::FInterpConstantTo(Wheel, Asked, Dt, bBack ? SteerOut : SteerIn);
	Move->SetSteeringInput(Wheel * Soft);

	// tyres
	int32 OnGrass = 0;
	const FTransform Place = Car->GetActorTransform();
	for (int32 k = 0; k < FMath::Min(4, Move->GetNumWheels()); ++k)
	{
		const FWheelStatus& State = Move->GetWheelState(k);
		bool bGrass = false;
		float Now = (k < 2 ? GripFront : GripRear) * (State.bInContact ? GripUnder(State.ContactPoint, bGrass) : 1.f);
		Now *= k >= 2 && bHandbrake ? GripHandbrake : 1.f;
		OnGrass += bGrass && State.bInContact;
		if (FMath::Abs(Now - Grip[k]) > 0.02f)
		{
			Grip[k] = Now;
			Move->SetWheelFrictionMultiplier(k, Now);
		}
	}
	if (OnGrass > 0 && Kmh > 3.f)
	{
		Car->GetMesh()->AddForce(Car->GetVelocity() * (-GrassDrag * 0.25f * OnGrass), NAME_None, true);
	}

	// the view widens with speed
	View = FMath::FInterpTo(View, FMath::Lerp(ViewSlow, ViewFast, FMath::Clamp((Kmh - 30.f) / 100.f, 0.f, 1.f)), Dt, 2.5f);
	Car->GetBackCamera()->SetFieldOfView(View);
}
