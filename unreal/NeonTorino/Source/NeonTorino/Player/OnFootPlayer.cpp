#include "OnFootPlayer.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Engine/OverlapResult.h"
#include "City/CitySystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "NeonTorinoPlayerController.h"
#include "Player/DeliverySystem.h"
#include "City/ShopInteriors.h"
#include "Transit/CityTraffic.h"

namespace
{
	constexpr float WalkSpeed = 190.f, RunSpeed = 540.f; // cm/s
	constexpr float HalfHeight = 88.f;
	constexpr float SafeFall = 900.f, FallHarm = 0.16f; // cm/s: a fall of 4 m; points for every cm/s more
	constexpr float SafeBlow = 250.f, BlowHarm = 0.075f; // the same for a car: 50 km/h take 85 points
	constexpr float PoolBed = -60.f; // cm: floors deeper than this are reached by a fall only in the pools, and water is soft
	constexpr float FaintSeconds = 4.f;
	constexpr int32 Bill = 200;
	const FVector Awake(-900.f, 2450.f, 1500.f); // on the square, in front of the Santuario; the ground is looked for below
}

AOnFootPlayer::AOnFootPlayer()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(32.f, HalfHeight);
	bUseControllerRotationYaw = false; // the camera turns freely, the body follows the way it walks
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.f, 540.f, 0.f);
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->JumpZVelocity = 420.f;
	Movement->AirControl = 0.25f;

	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(GetCapsuleComponent());
	Arm->TargetArmLength = 360.f;
	Arm->SocketOffset = FVector(0.f, 45.f, 60.f);
	Arm->bUsePawnControlRotation = true;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Arm);
	Pose = CreateDefaultSubobject<USceneComponent>(TEXT("Pose"));
	Pose->SetupAttachment(GetCapsuleComponent());
}

void AOnFootPlayer::BeginPlay()
{
	Super::BeginPlay();
	Body.Build(this, Pose, 2, -HalfHeight, 0, EWearer::Always);
}

float AOnFootPlayer::GetHealth() const
{
	const ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(GetController());
	return Mind ? Mind->Health : 100.f;
}

void AOnFootPlayer::Heal(float Points)
{
	if (ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(GetController()))
	{
		Mind->Health = FMath::Clamp(Mind->Health + Points, 0.f, 100.f);
	}
}

void AOnFootPlayer::Harm(float Points, FVector Push, bool bShot)
{
	APlayerController* Keys = Cast<APlayerController>(GetController());
	if (!Keys || HasFainted() || Points <= 0.f)
	{
		return;
	}
	SinceHarm = 0.f;
	if (ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(Keys); bShot && Mind)
	{
		const float Taken = FMath::Min(Mind->Armour, Points * 0.8f);
		Mind->Armour -= Taken;
		Points -= Taken;
	}
	Heal(-Points);
	if (!Push.IsNearlyZero())
	{
		LaunchCharacter(Push, true, true);
	}
	if (Keys->PlayerCameraManager)
	{
		Keys->PlayerCameraManager->StartCameraFade(FMath::Clamp(Points / 60.f, 0.25f, 0.7f), 0.f, 0.7f, FLinearColor(0.5f, 0.f, 0.f));
	}
	if (GetHealth() <= 0.f)
	{
		Down = 0.f;
	}
}

void AOnFootPlayer::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	const float Speed = -float(GetCharacterMovement()->Velocity.Z);
	if (Speed > SafeFall && Hit.ImpactPoint.Z > PoolBed)
	{
		UE_LOG(LogTemp, Log, TEXT("Hurt: a fall at %.0f cm/s"), Speed);
		Harm((Speed - SafeFall) * FallHarm, FVector::ZeroVector);
	}
}

void AOnFootPlayer::MindTheCars(float DeltaSeconds)
{
	// the cars of the traffic are moved, not pushed: they give no blows of their own, so their speed is measured here
	TArray<FOverlapResult> Found;
	FCollisionObjectQueryParams Kinds;
	Kinds.AddObjectTypesToQuery(ECC_Vehicle);
	Kinds.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(OnFootCars), false, this);
	const FVector At = GetActorLocation();
	GetWorld()->OverlapMultiByObjectType(Found, At, FQuat::Identity, Kinds, FCollisionShape::MakeSphere(900.f), Params);
	TMap<TWeakObjectPtr<UPrimitiveComponent>, FVector> Then = MoveTemp(Near);
	Near.Reset();
	const FCollisionShape Reach = FCollisionShape::MakeCapsule(44.f, HalfHeight - 12.f); // lower than the kerb is no blow
	for (const FOverlapResult& One : Found)
	{
		UPrimitiveComponent* Other = One.GetComponent();
		if (!Other || Near.Contains(Other))
		{
			continue;
		}
		const FVector Now = Other->GetComponentLocation();
		Near.Add(Other, Now);
		const FVector* Before = Then.Find(Other);
		if (!Before || DeltaSeconds < 0.001f || SinceHarm < 1.f)
		{
			continue;
		}
		const FVector Way = (Now - *Before) / DeltaSeconds;
		const float Speed = float(Way.Size2D());
		// faster than any car: it was put somewhere else
		if (Speed > SafeBlow && Speed < 9000.f && FVector::DotProduct(At - Now, Way) > 0.0 && Other->OverlapComponent(At, FQuat::Identity, Reach))
		{
			UE_LOG(LogTemp, Log, TEXT("Hurt: %s of %s at %.0f cm/s"), *Other->GetName(), *GetNameSafe(Other->GetOwner()), Speed);
			Harm((Speed - SafeBlow) * BlowHarm, Way.GetSafeNormal2D() * Speed * 0.8f + FVector(0.f, 0.f, 260.f));
		}
	}
}

void AOnFootPlayer::WakeUp()
{
	Down = -1.f;
	Pose->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	FHitResult Ground;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(OnFootWake), false, this);
	const FVector Foot = GetWorld()->LineTraceSingleByChannel(Ground, Awake, Awake - FVector(0.f, 0.f, 3000.f), ECC_Visibility, Params) ? Ground.ImpactPoint : FVector(Awake.X, Awake.Y, 0.f);
	GetCharacterMovement()->StopMovementImmediately();
	FVector Bed, Way;
	FString Hospital;
	if (AShopInteriors* const Shops = FindSystem<AShopInteriors>(GetWorld()))
	{
		Hospital = Shops->FindService(TEXT("care"), GetActorLocation(), Bed, Way);
	}
	SetActorLocation((Hospital.IsEmpty() ? Foot : Bed) + FVector(0.f, 0.f, HalfHeight + 10.f), false, nullptr, ETeleportType::TeleportPhysics);
	Near.Reset();
	Heal(100.f);
	if (ACityTraffic* const It = FindSystem<ACityTraffic>(GetWorld()))
	{
		It->Forget(); // the police do not follow someone to the hospital
	}
	if (ADeliverySystem* const It = FindSystem<ADeliverySystem>(GetWorld()))
	{
		It->Arrested(Bill); // paid, and a heist is over
	}
	if (ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(GetController()))
	{
		Mind->SetControlRotation(FRotator(-5.f, Hospital.IsEmpty() ? 70.f : float(Way.Rotation().Yaw), 0.f));
		Mind->AwakeAt = Hospital;
		Mind->AwakeFor = 7.f;
		Mind->Armour = 0.f;
		if (Mind->PlayerCameraManager)
		{
			Mind->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.5f, FLinearColor::Black);
		}
	}
}

void AOnFootPlayer::Board(USceneComponent* Bus, const FVector& At, float Back, float Front)
{
	AisleBack = Back;
	AisleFront = Front;
	bRiding = true;
	Carrier = Bus;
	Aboard = At;
	CarrierYaw = Bus->GetComponentRotation().Yaw;
	bAim = false;
	Near.Reset();
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	SetActorEnableCollision(false);
	Pose->SetVisibility(false, true);
	AttachToComponent(Bus, FAttachmentTransformRules::KeepWorldTransform);
	Stand(0.f);
}

void AOnFootPlayer::Alight(const FVector& To, float Yaw)
{
	bRiding = false;
	Carrier = nullptr;
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	SetActorLocationAndRotation(To, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	SetActorEnableCollision(true);
	Pose->SetVisibility(true, true);
	Arm->SetRelativeLocation(FVector::ZeroVector);
	GetCharacterMovement()->SetMovementMode(MOVE_Falling);
}

void AOnFootPlayer::Stand(float DeltaSeconds)
{
	APlayerController* Keys = Cast<APlayerController>(GetController());
	if (!Carrier || !Keys)
	{
		return;
	}
	float MouseX = 0.f, MouseY = 0.f;
	Keys->GetInputMouseDelta(MouseX, MouseY);
	AddControllerYawInput(MouseX);
	AddControllerPitchInput(-MouseY);
	// the eyes turn with the bus
	const float Yaw = Carrier->GetComponentRotation().Yaw;
	FRotator Look = Keys->GetControlRotation();
	Look.Yaw += FMath::FindDeltaAngleDegrees(CarrierYaw, Yaw);
	CarrierYaw = Yaw;
	Keys->SetControlRotation(Look);
	const float Ahead = (Keys->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (Keys->IsInputKeyDown(EKeys::S) ? 1.f : 0.f);
	const float Along = FMath::Cos(FMath::DegreesToRadians(Look.Yaw - Yaw));
	Aboard.X = FMath::Clamp(Aboard.X + Ahead * Along * 120.f * DeltaSeconds, AisleBack, AisleFront);
	SetActorRelativeLocation(Aboard + FVector(0.f, 0.f, 90.f));
	SetActorRelativeRotation(FRotator::ZeroRotator);
	Arm->TargetArmLength = 0.f;
	Arm->SocketOffset = FVector::ZeroVector;
	Arm->SetRelativeLocation(FVector(0.f, 0.f, 74.f)); // 1.64 m over the floor
	Camera->SetFieldOfView(85.f);
}

void AOnFootPlayer::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (HasFainted())
	{
		const float Fall = FMath::Clamp(Down / 0.5f, 0.f, 1.f);
		Pose->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -70.f * Fall), FRotator(88.f * Fall, 0.f, 0.f)); // on the back
		Body.Swing(0.f, 0.f);
		APlayerController* Keys = Cast<APlayerController>(GetController());
		if (Keys && Keys->PlayerCameraManager && Down < FaintSeconds - 1.5f && Down + DeltaSeconds >= FaintSeconds - 1.5f)
		{
			Keys->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.4f, FLinearColor::Black, false, true);
		}
		Down += DeltaSeconds;
		if (Down > FaintSeconds)
		{
			WakeUp();
		}
		return;
	}
	if (bRiding)
	{
		Stand(DeltaSeconds);
		return;
	}
	MindTheCars(DeltaSeconds);
	SinceHarm += DeltaSeconds;
	if (SinceHarm > 8.f)
	{
		Heal(2.f * DeltaSeconds);
	}
	if (APlayerController* Keys = Cast<APlayerController>(GetController()))
	{
		float MouseX = 0.f, MouseY = 0.f;
		Keys->GetInputMouseDelta(MouseX, MouseY);
		AddControllerYawInput(MouseX);
		AddControllerPitchInput(-MouseY);

		auto Axis = [Keys](const FKey& Plus, const FKey& Minus)
		{
			return (Keys->IsInputKeyDown(Plus) ? 1.f : 0.f) - (Keys->IsInputKeyDown(Minus) ? 1.f : 0.f);
		};
		const FRotator Look(0.f, Keys->GetControlRotation().Yaw, 0.f);
		AddMovementInput(Look.Vector(), Axis(EKeys::W, EKeys::S));
		AddMovementInput(FRotator(0.f, Look.Yaw + 90.f, 0.f).Vector(), Axis(EKeys::D, EKeys::A));
		GetCharacterMovement()->MaxWalkSpeed = Keys->IsInputKeyDown(EKeys::LeftShift) && !bAim ? RunSpeed * (Energy > 0.f ? 1.35f : 1.f) : WalkSpeed;
		Energy = FMath::Max(0.f, Energy - DeltaSeconds);
		if (Keys->WasInputKeyJustPressed(EKeys::SpaceBar))
		{
			Jump();
		}
	}
	// hands: close camera, the body turned where one looks
	FaceFor = FMath::Max(0.f, FaceFor - DeltaSeconds);
	const bool bFace = bAim || FaceFor > 0.f;
	GetCharacterMovement()->bOrientRotationToMovement = !bFace;
	if (bFace)
	{
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.f, GetControlRotation().Yaw, 0.f), DeltaSeconds, 18.f));
	}
	Arm->TargetArmLength = FMath::FInterpTo(Arm->TargetArmLength, bAim ? 170.f : 360.f, DeltaSeconds, 9.f);
	Arm->SocketOffset = FMath::VInterpTo(Arm->SocketOffset, bAim ? FVector(0.f, 62.f, 62.f) : FVector(0.f, 45.f, 60.f), DeltaSeconds, 9.f);
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, bAim ? 68.f : 90.f, DeltaSeconds, 9.f));
	const float Speed = float(GetVelocity().Size2D());
	Walked += Speed * DeltaSeconds * (Speed > 300.f ? 0.62f : 1.f); // longer steps when running
	Amount = FMath::FInterpTo(Amount, Speed < 10.f ? 0.f : Speed > 300.f ? 1.6f : 1.f, DeltaSeconds, 10.f);
	Body.Swing(Walked, Amount);
	for (int32 i = 0; i < 2; ++i)
	{
		if (bRaise[i])
		{
			Body.Hold(i == 0 ? FWalkingBody::RightArm : FWalkingBody::LeftArm, Raise[i], Bend[i]);
		}
	}
}
