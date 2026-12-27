#include "OnFootPlayer.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"

namespace
{
	constexpr float WalkSpeed = 190.f, RunSpeed = 540.f; // cm/s
	constexpr float HalfHeight = 88.f;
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
}

void AOnFootPlayer::BeginPlay()
{
	Super::BeginPlay();
	Body.Build(this, GetCapsuleComponent(), 2, -HalfHeight);
}

void AOnFootPlayer::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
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
		GetCharacterMovement()->MaxWalkSpeed = Keys->IsInputKeyDown(EKeys::LeftShift) ? RunSpeed * (Energy > 0.f ? 1.35f : 1.f) : WalkSpeed;
		Energy = FMath::Max(0.f, Energy - DeltaSeconds);
		if (Keys->WasInputKeyJustPressed(EKeys::SpaceBar))
		{
			Jump();
		}
	}
	const float Speed = float(GetVelocity().Size2D());
	Walked += Speed * DeltaSeconds * (Speed > 300.f ? 0.62f : 1.f); // longer steps when running
	Amount = FMath::FInterpTo(Amount, Speed < 10.f ? 0.f : Speed > 300.f ? 1.6f : 1.f, DeltaSeconds, 10.f);
	Body.Swing(Walked, Amount);
}
