#include "PoliceHelicopter.h"

#include "City/CityWeather.h"
#include "CityTraffic.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

DEFINE_LOG_CATEGORY_STATIC(LogHelicopter, Log, All);

namespace
{
	constexpr float Fastest = 5200.f, Pull = 900.f; // cm/s, cm/s2
	constexpr float Circle = 2600.f, Reach = 11000.f; // cm: round the player, as far as it sees
	constexpr int32 NumCars = 3;					  // with lights that light the street
	const FVector Mast(0.f, 0.f, 305.f), Hub(-665.f, -24.f, 225.f), Lamp(178.f, 0.f, 40.f);

	UStaticMesh* Part(const TCHAR* Name)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Vehicles/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

APoliceHelicopter::APoliceHelicopter()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	RootComponent = Body;
	Rotor = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rotor"));
	Tail = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Tail"));
	Rotor->SetupAttachment(Body);
	Tail->SetupAttachment(Body);
	Rotor->SetRelativeLocation(Mast);
	Tail->SetRelativeLocation(Hub);
	for (UStaticMeshComponent* C : {Body.Get(), Rotor.Get(), Tail.Get()})
	{
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Beam = CreateDefaultSubobject<USpotLightComponent>(TEXT("Beam"));
	Beam->SetupAttachment(Body);
	Beam->SetRelativeLocation(Lamp);
	Beam->SetMobility(EComponentMobility::Movable);
	Beam->SetIntensityUnits(ELightUnits::Candelas);
	Beam->SetLightColor(FLinearColor(0.85f, 0.92f, 1.f));
	Beam->SetInnerConeAngle(5.f);
	Beam->SetOuterConeAngle(7.5f);
	Beam->SetAttenuationRadius(14000.f);
	Beam->SetCastShadows(true);
	for (int32 i = 0; i < NumCars * 2; ++i)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Flasher%d"), i));
		L->SetupAttachment(Body);
		L->SetUsingAbsoluteLocation(true);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetLightColor(FLinearColor(0.05f, 0.2f, 1.f));
		L->SetAttenuationRadius(1800.f);
		L->SetCastShadows(false);
		L->SetVisibility(false);
		Flashers.Add(L);
	}
	Show(false);
}

void APoliceHelicopter::Show(bool bOn)
{
	for (USceneComponent* C : {static_cast<USceneComponent*>(Body), static_cast<USceneComponent*>(Rotor), static_cast<USceneComponent*>(Tail), static_cast<USceneComponent*>(Beam)})
	{
		C->SetVisibility(bOn);
	}
}

void APoliceHelicopter::Flash(const FVector& Eye)
{
	TArray<FTransform> Cars;
	Traffic->GetPoliceCars(Eye, NumCars, Cars);
	// left and right in turn, each with two quick flashes
	const float Beat = FMath::Fmod(Time, 0.8f) / 0.8f, Night = Weather ? Weather->GetNight() : 0.f;
	for (int32 i = 0; i < Flashers.Num(); ++i)
	{
		const int32 Car = i / 2;
		const float Mine = FMath::Fmod(Beat + (i % 2 ? 0.5f : 0.f) + 0.23f * Car, 1.f);
		const bool bOn = Cars.IsValidIndex(Car) && (Mine < 0.12f || (Mine > 0.2f && Mine < 0.32f));
		if (bOn)
		{
			Flashers[i]->SetWorldLocation(Cars[Car].TransformPosition(FVector(-10.f, i % 2 ? 55.f : -55.f, 185.f)));
			Flashers[i]->SetIntensity(FMath::Lerp(900.f, 260.f, Night));
		}
		if (Flashers[i]->IsVisible() != bOn)
		{
			Flashers[i]->SetVisibility(bOn);
		}
	}
}

void APoliceHelicopter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	Time += Dt;
	if (!Traffic)
	{
		if (TActorIterator<ACityTraffic> It(GetWorld()); It)
		{
			Traffic = *It;
		}
	}
	if (!Weather)
	{
		if (TActorIterator<ACityWeather> It(GetWorld()); It)
		{
			Weather = *It;
		}
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Pawn || !Traffic)
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	Flash(At);
	Wait -= Dt;
	if (State == EState::Away)
	{
		if (Traffic->GetWanted() < FromLevel || Wait > 0.f)
		{
			return;
		}
		if (!Body->GetStaticMesh())
		{
			Body->SetStaticMesh(Part(TEXT("SM_Police_Helicopter")));
			Rotor->SetStaticMesh(Part(TEXT("SM_Police_Helicopter_Rotor")));
			Tail->SetStaticMesh(Part(TEXT("SM_Police_Helicopter_Tail")));
		}
		// from behind the houses, out of sight
		State = EState::Follows;
		Angle = FMath::FRandRange(0.f, 2.f * PI);
		SetActorLocation(At + FVector(FMath::Cos(Angle) * 45000.f, FMath::Sin(Angle) * 45000.f, Height * 1.4f));
		Speed = FVector::ZeroVector;
		Aim = At;
		Wait = Fuel;
		Show(true);
		UE_LOG(LogHelicopter, Log, TEXT("The helicopter comes"));
	}

	const FVector Now = GetActorLocation();
	FVector Goal;
	if (State == EState::Follows)
	{
		Angle += 0.16f * Dt;
		Goal = At + Pawn->GetVelocity() * 0.8f + FVector(FMath::Cos(Angle) * Circle, FMath::Sin(Angle) * Circle, 0.f);
		Goal.Z = FMath::Max(At.Z, 0.0) + Height;
		if (Wait <= 0.f || Traffic->GetWanted() == 0)
		{
			State = EState::Leaves;
			bSees = false;
			Speed.Z = 200.f;
		}
	}
	else
	{
		Goal = Now + (Now - At).GetSafeNormal2D() * 20000.f + FVector(0.f, 0.f, 800.f);
		if (FVector::Dist2D(Now, At) > 60000.f)
		{
			State = EState::Away;
			Wait = Refuel;
			Show(false);
			return;
		}
	}
	// towards the goal, slower as it gets there
	const FVector To = Goal - Now, Want = To.GetSafeNormal() * FMath::Min(double(Fastest), To.Size() * 0.7);
	Speed += (Want - Speed).GetClampedToMaxSize(Pull * Dt);
	SetActorLocation(Now + Speed * Dt);
	// the nose where it flies, or to the player when it hovers; leaning into the way
	const FVector Face = Speed.Size2D() > 1200.0 ? Speed : At - Now;
	const FRotator Before = GetActorRotation();
	const float Yaw = float(Before.Yaw) + FMath::Clamp(FMath::FindDeltaAngleDegrees(float(Before.Yaw), float(Face.Rotation().Yaw)), -60.f * Dt, 60.f * Dt);
	const FVector Local = FRotator(0.f, Yaw, 0.f).UnrotateVector(Speed);
	SetActorRotation(FRotator(FMath::FInterpTo(float(Before.Pitch), float(-Local.X) / Fastest * 16.f, Dt, 1.5f), Yaw, FMath::FInterpTo(float(Before.Roll), float(Local.Y) / Fastest * 18.f, Dt, 1.5f)));
	Turned = FMath::Fmod(Turned + 2100.f * Dt, 360.f);
	Rotor->SetRelativeRotation(FRotator(0.f, Turned, 0.f));
	Tail->SetRelativeRotation(FRotator(FMath::Fmod(Turned * 4.f, 360.f), 0.f, 0.f));

	if ((NextLook -= Dt) <= 0.f)
	{
		NextLook = 0.2f;
		bSees = false;
		if (State == EState::Follows && FVector::Dist2D(Now, At) < Reach)
		{
			// a roof hides; the player's own car does not
			FCollisionQueryParams Params(SCENE_QUERY_STAT(HelicopterSees), false, this);
			Params.AddIgnoredActor(Pawn);
			FHitResult Hit;
			bSees = !GetWorld()->LineTraceSingleByObjectType(Hit, Now - FVector(0.f, 0.f, 150.f), At + FVector(0.f, 0.f, 60.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params);
		}
		if (bSees)
		{
			Traffic->SeenFromAbove();
		}
	}
	// the beam stays on the player, or searches round the last place
	const FVector Spot = bSees ? At : Aim + FVector(FMath::Sin(Time * 0.9f), FMath::Cos(Time * 0.7f), 0.f) * 14.f;
	Aim = FMath::VInterpTo(Aim, Spot, Dt, 3.f);
	Beam->SetWorldRotation((Aim - Beam->GetComponentLocation()).Rotation());
	const float Night = Weather ? Weather->GetNight() : 0.f;
	Beam->SetIntensity(Night * 26000.f);
}

FString APoliceHelicopter::GetWords(bool bItalian) const
{
	if (State != EState::Follows)
	{
		return FString();
	}
	return bSees ? (bItalian ? TEXT("L'elicottero ti vede: cerca un tetto") : TEXT("The helicopter sees you: find a roof"))
				 : (bItalian ? TEXT("L'elicottero ti sta cercando") : TEXT("The helicopter is looking for you"));
}
