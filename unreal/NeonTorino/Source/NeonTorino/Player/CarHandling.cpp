#include "CarHandling.h"

#include "CarDents.h"
#include "CarSkin.h"
#include "CarSmoke.h"
#include "Camera/CameraComponent.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "City/CityWeather.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInterface.h"
#include "NeonTorinoPawn.h"
#include "Transit/CarModels.h"
#include "Transit/TramNetwork.h"
#include "City/CityAudio.h"

UCarHandling::UCarHandling()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UCarHandling::SetUp()
{
	Torque = -1.f;
	for (float& Tyre : Grip)
	{
		Tyre = -1.f;
	}
	SetEngine();
	Move->SetDragCoefficient(Drag);
	Move->SetDownforceCoefficient(Downforce);
	for (int32 k = 0; k < Move->GetNumWheels(); ++k)
	{
		if (k < 2 && Spec.Lock > 0.f)
		{
			Move->SetWheelMaxSteerAngle(k, Spec.Lock);
		}
		Move->SetWheelMaxBrakeTorque(k, (k < 2 ? BrakeTorqueFront : BrakeTorqueRear) * Spec.Brakes);
		Move->SetABSEnabled(k, true);
		if (k >= 2)
		{
			Move->SetWheelHandbrakeTorque(k, HandbrakeTorque);
		}
	}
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
	Spec.Torque = EngineTorque; // the car the game starts with
	OwnMass = Move->Mass;
	SetUp();
	View = ViewSlow;
	USpringArmComponent* Arm = Car->GetBackSpringArm();
	Arm->TargetArmLength = ViewDistance;
	Arm->SocketOffset = FVector::ZeroVector;
	Arm->TargetOffset.Z = ViewHeight; // over the roofs of the parked cars
	Arm->bDoCollisionTest = false; // RoomBehind looks for the walls
	Behind = ViewDistance;
	Car->GetFollowCamera()->SetFieldOfView(ViewSlow);
	Car->GetFrontSpringArm()->SetRelativeLocation(FVector(105.f, 0.f, 128.f));
}

void UCarHandling::NextView()
{
	Mode = (Mode + 1) % 4;
	const bool bBonnet = Mode == 3;
	Car->GetFollowCamera()->SetActive(bBonnet);
	Car->GetBackCamera()->SetActive(!bBonnet);
	const float Far[] = {1.f, 1.6f, 0.72f, 1.f};
	Behind = ViewDistance * Far[Mode];
	LookYaw = LookPitch = 0.f;
}

float UCarHandling::RoomBehind(const FVector& From, const FVector& To) const
{
	// only the walls of the city stop the view: trees, lamps and parked cars are instances, and too small to hide behind
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CarView), false, Car);
	for (int32 Try = 0; Try < 8; ++Try)
	{
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Camera, Params))
		{
			break;
		}
		if (Hit.GetComponent() && !Hit.GetComponent()->IsA<UInstancedStaticMeshComponent>() && Hit.GetComponent()->Mobility == EComponentMobility::Static)
		{
			return FMath::Max(300.f, Hit.Distance - 25.f); // never inside the car
		}
		Params.AddIgnoredComponent(Hit.GetComponent());
	}
	return float(FVector::Distance(From, To));
}

void UCarHandling::Look(float Dt, float Kmh)
{
	const APlayerController* Keys = Cast<APlayerController>(Car->GetController());
	float X = 0.f, Y = 0.f;
	bool bBehind = false;
	if (Keys)
	{
		Keys->GetInputMouseDelta(X, Y);
		X = X * MouseSpeed + Keys->GetInputAnalogKeyState(EKeys::Gamepad_RightX) * 120.f * Dt;
		Y = Y * MouseSpeed + Keys->GetInputAnalogKeyState(EKeys::Gamepad_RightY) * 70.f * Dt;
		bBehind = Keys->IsInputKeyDown(EKeys::X);
		if (Keys->WasInputKeyJustPressed(EKeys::C) || Keys->WasInputKeyJustPressed(EKeys::Gamepad_RightThumbstick))
		{
			NextView();
		}
	}
	LookedFor = FMath::Abs(X) + FMath::Abs(Y) > 0.05f ? 0.f : LookedFor + Dt;
	LookYaw = FRotator::NormalizeAxis(LookYaw + X);
	LookPitch = FMath::Clamp(LookPitch + Y, -45.f, 24.f);
	if (LookedFor > 1.5f && Kmh > 10.f) // back behind the car once it moves
	{
		LookYaw = FMath::FInterpTo(LookYaw, 0.f, Dt, 2.5f);
		LookPitch = FMath::FInterpTo(LookPitch, 0.f, Dt, 2.5f);
	}
	const FRotator Way(LookPitch, LookYaw + (bBehind ? 180.f : 0.f), 0.f);
	USpringArmComponent* Arm = Car->GetBackSpringArm();
	Arm->CameraRotationLagSpeed = LookedFor < 1.5f || bBehind ? 14.f : 5.f;
	Arm->SetRelativeRotation(Way + FRotator(ViewPitch, 0.f, 0.f));
	Car->GetFrontSpringArm()->SetRelativeRotation(Way);
	const FVector From = Arm->GetComponentLocation() + Arm->TargetOffset;
	const FVector Back = (Car->GetBackCamera()->GetComponentLocation() - From).GetSafeNormal();
	const float Room = RoomBehind(From, From + Back * Behind);
	// in at once, out slowly
	Arm->TargetArmLength = Room < Arm->TargetArmLength ? Room : FMath::FInterpTo(Arm->TargetArmLength, Room, Dt, 4.f);
}

void UCarHandling::Be(int32 Model)
{
	if (!Move || Model < 0 || Model >= CarModels::Num)
	{
		return;
	}
	Spec = UCarSpecs::Of(Model);
	Hold = Spec.Grip;
	// weight and driven wheels are read when the vehicle is made: it is made again
	Move->Mass = Spec.Mass > 0.f ? Spec.Mass : OwnMass;
	Move->DifferentialSetup.DifferentialType = Spec.Drive == ECarDrive::Front ? EVehicleDifferential::FrontWheelDrive
		: Spec.Drive == ECarDrive::All ? EVehicleDifferential::AllWheelDrive : EVehicleDifferential::RearWheelDrive;
	Move->DifferentialSetup.FrontRearSplit = 0.5f;
	Move->ResetVehicleState();
	SetUp();
	bKnown = false;
}

void UCarHandling::SetEngine()
{
	// whole down to half health, then it fades to a third
	const float Now = Spec.Torque * Power * FMath::GetMappedRangeValueClamped(FVector2f(0.f, 50.f), FVector2f(0.33f, 1.f), Health);
	if (Move && FMath::Abs(Now - Torque) > 1.f)
	{
		Torque = Now;
		Move->SetMaxEngineTorque(Now);
	}
}

void UCarHandling::SetHealth(float Value)
{
	Health = FMath::Clamp(Value, 0.f, 100.f);
	SetEngine();
	const TArray<UStaticMeshComponent*> Bodies = Shell();
	for (UStaticMeshComponent* Body : Bodies)
	{
		UCarDents::Clear(Body);
	}
	UCarDents::Old(Bodies, Health);
}

int32 UCarHandling::TakeDrift()
{
	const int32 Prize = DriftPrize;
	DriftPrize = 0;
	return Prize;
}

float UCarHandling::TakeJump(FVector& From)
{
	const float Metres = JumpMetres;
	JumpMetres = 0.f;
	From = TookOff;
	return Metres;
}

bool UCarHandling::OnGround() const
{
	bool bAny = false;
	for (int32 k = 0; k < Move->GetNumWheels(); ++k)
	{
		bAny |= Move->GetWheelState(k).bInContact;
	}
	return bAny;
}

void UCarHandling::Shake(float Strength, float Seconds) const
{
	// Unreal sends it to a controller only when that is what the player holds
	if (APlayerController* Hands = Cast<APlayerController>(Car->GetController()))
	{
		Hands->PlayDynamicForceFeedback(FMath::Clamp(Strength, 0.f, 1.f), Seconds, true, true, true, true);
	}
}

void UCarHandling::Jump(float Dt)
{
	const FVector Place = Car->GetActorLocation();
	if (!OnGround())
	{
		if (AirTime == 0.f)
		{
			TookOff = Place;
		}
		AirTime += Dt;
		LandedFor = 0.f;
		bLanded = false;
	}
	else if (AirTime > 0.f)
	{
		if (!bLanded)
		{
			bLanded = true;
			JumpEnd = Place;
			if (AirTime > 0.25f)
			{
				Shake(AirTime * 0.8f, 0.25f);
			}
		}
		// it counts when the car is still on its wheels and moving a moment later
		if ((LandedFor += Dt) > 0.5f)
		{
			const float Metres = float(FVector::Dist2D(TookOff, JumpEnd)) * 0.01f;
			if (AirTime > 0.45f && Metres > 5.f && Metres < 120.f && Car->GetActorUpVector().Z > 0.7 && Car->GetVelocity().Size2D() > 200.0)
			{
				JumpMetres = Metres;
			}
			AirTime = LandedFor = 0.f;
		}
	}
}

void UCarHandling::Slide(float Dt)
{
	const FVector Velocity = Car->GetVelocity();
	const float Speed = float(Velocity.Size2D());
	const float Ahead = float(FVector::DotProduct(Velocity, Car->GetActorForwardVector()));
	const float Across = float(FMath::Abs(FVector::DotProduct(Velocity, Car->GetActorRightVector())));
	// sideways by more than 15 degrees or so, at more than 30 km/h, still going forwards
	if (OnGround() && Speed > 830.f && Ahead > 0.f && Across > Speed * 0.26f)
	{
		DriftTime += Dt;
		DriftPause = 0.f;
		Drift += Dt * Across * 0.01f * (1.f + DriftTime * 0.5f); // the longer, the better
	}
	else if (DriftTime > 0.f && (DriftPause += Dt) > 0.8f)
	{
		DriftPrize = DriftTime > 1.f ? FMath::Min(200, FMath::RoundToInt(Drift * 0.8f)) : 0;
		Drift = DriftTime = DriftPause = 0.f;
	}
}

FBox UCarHandling::Struck(const FVector& Push) const
{
	// rays towards what threw the car back, side by side at two heights: those that find it nearest are where it touches
	const FVector Side(-Push.Y, Push.X, 0.f);
	FCollisionObjectQueryParams Things;
	for (const ECollisionChannel Kind : {ECC_WorldStatic, ECC_WorldDynamic, ECC_PhysicsBody, ECC_Vehicle})
	{
		Things.AddObjectTypesToQuery(Kind);
	}
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(CarStruck), false, Car);
	TArray<TPair<float, FVector>> Found;
	float Nearest = 1e9f;
	for (const float Z : {45.f, 85.f})
	{
		for (int32 k = -12; k <= 12; ++k)
		{
			const FVector From = Car->GetActorLocation() + Side * (k * 18.f) + FVector(0, 0, Z);
			FHitResult Hit;
			// up to where the car itself ends on this side
			const FVector Along = Car->GetActorTransform().InverseTransformVectorNoScale(Push);
			const float Across = float(FMath::Abs(Along.X) * 85.0 + FMath::Abs(Along.Y) * 200.0);
			if (FMath::Abs(k * 18.f) < Across && GetWorld()->LineTraceSingleByObjectType(Hit, From, From - Push * 340.f, Things, Params) && Hit.ImpactNormal.Z < 0.7f)
			{
				Found.Emplace(Hit.Distance, Hit.ImpactPoint);
				Nearest = FMath::Min(Nearest, Hit.Distance);
			}
		}
	}
	FBox Out(ForceInit);
	for (const TPair<float, FVector>& Point : Found)
	{
		if (Point.Key < Nearest + 25.f)
		{
			Out += Point.Value;
		}
	}
	return Out;
}

TArray<UStaticMeshComponent*> UCarHandling::Shell() const
{
	TArray<UStaticMeshComponent*> Out;
	const UCarSkin* Skin = Car ? Car->FindComponentByClass<UCarSkin>() : nullptr;
	if (Skin)
	{
		Out.Add(Skin->GetBody());
	}
	else if (Car)
	{
		TArray<UStaticMeshComponent*> All;
		Car->GetComponents(All);
		for (UStaticMeshComponent* Part : All)
		{
			const FString Name = Part->GetStaticMesh() ? Part->GetStaticMesh()->GetName() : FString();
			if (Name.StartsWith(TEXT("SM_")) && !Name.Contains(TEXT("Wheel")))
			{
				Out.Insert(Part, Name.Contains(TEXT("Glass")) ? Out.Num() : 0);
			}
		}
	}
	return Out;
}

void UCarHandling::Crash(float Dt)
{
	const FVector Now = Car->GetVelocity();
	const float Lost = float((Now - Before).Size2D()) * 0.01f; // m/s; braking at 1.2 g for a tick of 1/30 s is 0.4
	if (bKnown && Lost > CrashFrom && Lost < 80.f)
	{
		Health = FMath::Max(0.f, Health - (Lost - CrashFrom) * CrashHarm);
		Drift = DriftTime = DriftPause = 0.f; // a slide into a wall is worth nothing
		AirTime = LandedFor = 0.f;			   // nor is a jump
		Shake(0.3f + Lost * 0.06f, 0.15f + Lost * 0.02f);
		SetEngine();
		const FVector Push = (Now - Before).GetSafeNormal2D();
		const FBox Felt = Struck(Push);
		const FVector Where = Felt.IsValid ? Felt.GetCenter() : Car->GetActorLocation() - Push * 200.f + FVector(0, 0, 50.f);
		const FVector Half = Felt.IsValid ? Felt.GetExtent() : FVector::ZeroVector;
		UCarDents::Blow(Shell(), Where, Push, Lost, float((Half - Push * FVector::DotProduct(Half, Push)).Size2D()));
	}
	Before = Now;
	bKnown = true;
}

void UCarHandling::Smoke(float Dt)
{
	const FVector Velocity = Car->GetVelocity();
	const float Across = float(FMath::Abs(FVector::DotProduct(Velocity, Car->GetActorRightVector())));
	const bool bWet = Weather && Weather->GetWet() > 0.4f;
	NextTyre -= Dt;
	if (NextTyre <= 0.f && !bWet && Velocity.Size() > 450.0 && (Across > 380.f || bHandbrake))
	{
		NextTyre = 0.055f;
		for (int32 k = 2; k < FMath::Min(4, Move->GetNumWheels()); ++k)
		{
			const FWheelStatus& State = Move->GetWheelState(k);
			if (State.bInContact)
			{
				ACarSmoke::Get(GetWorld())->Puff(State.ContactPoint + FVector(0, 0, 18.f), Velocity * 0.12f, 60.f, 0.f, 0.7f);
			}
		}
	}
	NextPuff -= Dt;
	if (NextPuff <= 0.f && Health < 50.f)
	{
		NextPuff = FMath::Lerp(0.09f, 0.22f, Health / 50.f);
		const FVector Bonnet = Car->GetActorLocation() + Car->GetActorForwardVector() * 150.f + FVector(0, 0, 85.f);
		ACarSmoke::Get(GetWorld())->Puff(Bonnet, Velocity * 0.55f + FVector(0, 0, 70.f), 38.f, 1.f - Health / 50.f * 0.7f, 0.85f);
	}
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

float UCarHandling::Rail(int32 k, const FVector& Ground, float Kmh)
{
	const FVector2D Now(Ground), Was = WheelWas[k];
	const bool bKnew = bWheelKnown[k] && FVector2D::DistSquared(Now, Was) < FMath::Square(500.0);
	WheelWas[k] = Now;
	bWheelKnown[k] = true;
	bool bOn = false;
	FVector2D Along;
	if (!Trams || !Trams->CrossesRail(bKnew ? Was : Now, Now, bOn, Along) && !bOn)
	{
		return 1.f;
	}
	const FVector2D Way = FVector2D(Car->GetVelocity()).GetSafeNormal();
	const float With = bOn ? float(FMath::Abs(FVector2D::DotProduct(Way, Along))) : 0.f;
	if (With > 0.94f) // within 20 degrees: the tyre runs on the steel
	{
		return FMath::Lerp(GripRail, GripRailWet, Weather ? Weather->GetWet() : 0.f);
	}
	bool bOnNow = false;
	FVector2D Unused;
	if (bKnew && Kmh > 8.f && Trams->CrossesRail(Was, Now, bOnNow, Unused))
	{
		const float Strong = FMath::Clamp(Kmh / 50.f, 0.2f, 1.6f);
		Car->GetMesh()->AddImpulseAtLocation(FVector(0, 0, Car->GetMesh()->GetMass() * 0.25f * RailKnock * Strong), Ground);
		Shake(0.15f * Strong, 0.06f);
		if (Audio && k % 2 == 0)
		{
			Audio->Thump(0.14f * Strong);
		}
	}
	return 1.f;
}

void UCarHandling::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	if (!Weather)
	{
		TActorIterator<ACityWeather> It(GetWorld());
		Weather = It ? *It : nullptr;
		TActorIterator<ATramNetwork> Lines(GetWorld());
		Trams = Lines ? *Lines : nullptr;
		TActorIterator<ACityAudio> Ear(GetWorld());
		Audio = Ear ? *Ear : nullptr;
	}
	const float Kmh = float(Car->GetVelocity().Size()) * 0.036f;

	// the engine gives up in the last 8 km/h before the top speed
	Power = Spec.TopSpeed > 0.f ? FMath::Clamp((Spec.TopSpeed - Kmh) / 8.f, 0.f, 1.f) : 1.f;
	SetEngine();

	// steering: a key is all or nothing, the hands are not; less lock the faster one goes
	const float Soft = FMath::Lerp(1.f, SteerFast, FMath::Clamp((Kmh - 15.f) / FMath::Max(1.f, SteerFastSpeed - 15.f), 0.f, 1.f));
	const bool bBack = FMath::Abs(Asked) < FMath::Abs(Wheel) || Asked * Wheel < 0.f;
	Wheel = FMath::FInterpConstantTo(Wheel, Asked, Dt, bBack ? SteerOut : SteerIn * Spec.Steering);
	Move->SetSteeringInput(Wheel * Soft);

	// tyres
	int32 OnGrass = 0;
	const FTransform Place = Car->GetActorTransform();
	for (int32 k = 0; k < FMath::Min(4, Move->GetNumWheels()); ++k)
	{
		const FWheelStatus& State = Move->GetWheelState(k);
		bool bGrass = false;
		float Now = Hold * (k < 2 ? GripFront : GripRear) * (State.bInContact ? GripUnder(State.ContactPoint, bGrass) : 1.f);
		Now *= bGrass ? Spec.Grass : 1.f;
		Now *= k >= 2 && bHandbrake ? GripHandbrake : 1.f;
		OnGrass += bGrass && State.bInContact;
		if (State.bInContact)
		{
			Now *= Rail(k, State.ContactPoint, Kmh);
		}
		else
		{
			bWheelKnown[k] = false;
		}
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

	Crash(Dt);
	Slide(Dt);
	Jump(Dt);
	if (OnGrass > 1 && Kmh > 20.f)
	{
		Shake(0.12f + Kmh * 0.001f, 0.1f); // the lawn under the wheels
	}
	Smoke(Dt);

	// the view widens with speed
	View = FMath::FInterpTo(View, FMath::Lerp(ViewSlow, ViewFast, FMath::Clamp((Kmh - 30.f) / 100.f, 0.f, 1.f)), Dt, 2.5f);
	Car->GetBackCamera()->SetFieldOfView(View);
	Look(Dt, Kmh);
}
