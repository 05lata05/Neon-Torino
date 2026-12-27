#include "Fireworks.h"

#include "CityAudio.h"
#include "CityCalendar.h"
#include "CityWeather.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	constexpr double Every = 0.8, Rise = 1.3, Burn = 2.6; // seconds between two rockets, going up, falling
}

AFireworks::AFireworks()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFireworks::BeginPlay()
{
	Super::BeginPlay();
	UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CityGlow.M_CityGlow"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	const FLinearColor Paint[Colours] = {{1.f, 0.10f, 0.08f}, {0.15f, 0.9f, 0.2f}, {0.2f, 0.4f, 1.f}, {1.f, 0.65f, 0.15f}, {0.9f, 0.9f, 1.f}};
	// the sparks stand still on a ball 1 m wide: a rocket is the whole ball that grows, falls and fades, which costs next to nothing
	TArray<FTransform> Round;
	for (int32 k = 0; k < Sparks; ++k)
	{
		const double Z = 1.0 - 2.0 * (k + 0.5) / Sparks, Turn = 2.39996 * k, Flat = FMath::Sqrt(1.0 - Z * Z);
		Round.Emplace(FQuat::Identity, FVector(Flat * FMath::Cos(Turn), Flat * FMath::Sin(Turn), Z) * 50.0 * (0.8 + 0.3 * CityCalendar::Chance(1, k, 78)), FVector(0.022));
	}
	for (int32 i = 0; i < Colours; ++i)
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Ball);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetVisibleInRayTracing(false);
		C->bAffectDynamicIndirectLighting = false;
		C->bAffectDistanceFieldLighting = false;
		C->SetUsingAbsoluteLocation(true);
		C->SetVisibility(false);
		if (Glow)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Glow, this);
			M->SetVectorParameterValue(TEXT("Color"), Paint[i]);
			M->SetScalarParameterValue(TEXT("Strength"), 45.f);
			C->SetMaterial(0, M);
		}
		C->RegisterComponent();
		C->AddInstances(Round, false, false);
		Fire.Add(C);
	}
}

bool AFireworks::IsOn() const
{
	if (!Weather || Weather->GetRainAmount() > 0.3f)
	{
		return false;
	}
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	return (Day.Month == 12 && Day.Date == 31 && Hour > 23.8f) || (Day.Month == 1 && Day.Date == 1 && Hour < 1.f) || (Day.Month == 6 && Day.Date == 24 && Hour > 22.4f && Hour < 23.4f);
}

void AFireworks::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Weather)
	{
		if (TActorIterator<ACityWeather> It(GetWorld()); It)
		{
			Weather = *It;
		}
		return;
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	const bool bOn = Pawn && IsOn();
	if (bOn != bLit)
	{
		bLit = bOn;
		Clock = 0.0;
		LastBang = -1;
		for (UInstancedStaticMeshComponent* C : Fire)
		{
			C->SetVisibility(bOn);
		}
		Centre = !bOn ? FVector::ZeroVector : Weather->GetDay().Month == 6 ? FVector(62400.0, 1100.0, 0.0) : FVector(Pawn->GetActorLocation().X, Pawn->GetActorLocation().Y, 0.0);
	}
	if (!bOn)
	{
		return;
	}
	Clock += DeltaSeconds;
	const bool bPatron = Weather->GetDay().Month == 6;
	const int32 Newest = int32(Clock / Every);
	// one colour never has two rockets in the sky: five take turns, and each is out after less than five times Every
	for (int32 k = FMath::Max(0, Newest - Colours + 1); k <= Newest; ++k)
	{
		const double Age = Clock - k * Every;
		auto Luck = [k](int32 Kind) { return double(CityCalendar::Chance(k, Kind, 77)); };
		const double Angle = 2.0 * PI * Luck(0), Away = bPatron ? 6000.0 * Luck(1) : 11000.0 + 24000.0 * Luck(1);
		const FVector From = Centre + FVector(FMath::Cos(Angle) * Away, FMath::Sin(Angle) * Away, 1500.0);
		const FVector Top = From + FVector(1500.0 * (Luck(2) - 0.5), 1500.0 * (Luck(3) - 0.5), 6500.0 + 4000.0 * Luck(4));
		const double Fast = 2600.0 + 1600.0 * Luck(5), Burst = Age - Rise;
		UInstancedStaticMeshComponent* Ball = Fire[k % Colours];
		const double Up = FMath::Clamp(Age / Rise, 0.0, 1.0);
		// going up as one bright point; then wider, slowed by the air, and pulled down
		const double Wide = Burst < 0.0 ? 60.0 : 60.0 + 2.0 * Fast * (1.0 - FMath::Exp(-1.8 * Burst)) / 1.8;
		const FVector At = Burst < 0.0 ? FMath::Lerp(From, Top, 1.0 - FMath::Square(1.0 - Up)) : Top - FVector(0.0, 0.0, 260.0 * Burst * Burst);
		Ball->SetWorldLocation(At);
		Ball->SetRelativeScale3D(FVector(Wide / 100.0));
		Ball->SetVisibility(Burst < Burn);
		if (UMaterialInstanceDynamic* Paint = Cast<UMaterialInstanceDynamic>(Ball->GetMaterial(0)))
		{
			const double Left = FMath::Clamp(1.0 - Burst / Burn, 0.0, 1.0);
			Paint->SetScalarParameterValue(TEXT("Strength"), float(60.0 * Left * Left * (Burst > 1.4 ? 0.6 + 0.4 * FMath::Sin(45.0 * Burst) : 1.0)));
		}
		if (Burst > 0.0 && k > LastBang)
		{
			LastBang = k;
			if (TActorIterator<ACityAudio> Sound(GetWorld()); Sound)
			{
				Sound->Shot(float(FMath::Clamp(3500.0 / FVector::Dist(Top, Pawn->GetActorLocation()), 0.05, 0.4)));
			}
		}
	}
}
