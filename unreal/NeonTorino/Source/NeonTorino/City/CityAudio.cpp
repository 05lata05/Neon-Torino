#include "CityAudio.h"

#include "ChaosWheeledVehicleMovementComponent.h"
#include "CityWeather.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "NeonTorinoPawn.h"
#include "Player/OnFootPlayer.h"
#include "SantaRitaData.h"
#include "Transit/CityTraffic.h"
#include "Transit/PoliceHelicopter.h"
#include "Transit/GttTram.h"

UCitySynth::UCitySynth(const FObjectInitializer& ObjectInitializer) : Super(ObjectInitializer)
{
	NumChannels = 2;
	bAllowSpatialization = false; // left and right are already in the sound
}

bool UCitySynth::Init(int32& SampleRate)
{
	NumChannels = 2;
	Sound.Start(float(SampleRate));
	return true;
}

int32 UCitySynth::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	Sound.Fill(OutAudio, NumSamples / 2);
	return NumSamples;
}

ACityAudio::ACityAudio()
{
	PrimaryActorTick.bCanEverTick = true;
	Synth = CreateDefaultSubobject<UCitySynth>(TEXT("Synth"));
	SetRootComponent(Synth);
}

void ACityAudio::BeginPlay()
{
	Super::BeginPlay();
	FSantaRitaData Data;
	if (Data.Load(GetWorld()))
	{
		Church = Data.ToWorld(0.0, 0.0); // the map's origin is the Santuario
	}
	Synth->Start();
	Synth->SetVolumeMultiplier(Volume);
}

void ACityAudio::Shot(float Loud)
{
	Synth->Sound.In.Shot = FMath::Clamp(Loud, 0.05f, 1.f);
}

void ACityAudio::Thump(float Loud)
{
	Synth->Sound.In.Bump = FMath::Clamp(Loud, 0.05f, 1.f);
}

void ACityAudio::NextRadio()
{
	Radio = (Radio + 1) % 3;
	ShowRadio = 3.f;
}

void ACityAudio::ToggleSound()
{
	bOn = !bOn;
	Synth->SetVolumeMultiplier(bOn ? Volume : 0.f);
}

FString ACityAudio::GetRadioShown() const
{
	return ShowRadio <= 0.f ? FString() : Radio == 0 ? FString(TEXT("Radio off")) : GetRadioName();
}

FString ACityAudio::GetRadioName() const
{
	return Radio == 1 ? TEXT("Radio Mole FM") : Radio == 2 ? TEXT("Po Lounge") : TEXT("");
}

void ACityAudio::Tick(float Dt)
{
	Super::Tick(Dt);
	ShowRadio = FMath::Max(0.f, ShowRadio - Dt);
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	if (!Weather)
	{
		TActorIterator<ACityWeather> It(GetWorld());
		Weather = It ? *It : nullptr;
	}
	if (!Traffic)
	{
		TActorIterator<ACityTraffic> It(GetWorld());
		Traffic = It ? *It : nullptr;
	}
	FCitySoundState& In = Synth->Sound.In;
	const FVector At = Pawn->GetActorLocation(), Velocity = Pawn->GetVelocity();
	FVector Eye;
	FRotator View;
	Player->GetPlayerViewPoint(Eye, View);

	// the car
	const ANeonTorinoPawn* Car = Cast<ANeonTorinoPawn>(Pawn);
	const UChaosWheeledVehicleMovementComponent* Move = Car ? Car->GetChaosVehicleMovement() : nullptr;
	In.Engine = Move ? 1.f : 0.f;
	In.Speed = Move ? float(Velocity.Size()) / 100.f : 0.f;
	if (Move)
	{
		In.Rpm = FMath::Clamp(Move->GetEngineRotationSpeed(), 850.f, 7500.f);
		In.Throttle = FMath::Abs(const_cast<UChaosWheeledVehicleMovementComponent*>(Move)->GetThrottleInput());
		// how much the car goes sideways, or has its wheels locked, while they touch the ground
		int32 Touching = 0;
		float Slide = 0.f;
		for (int32 k = 0; k < Move->GetNumWheels(); ++k)
		{
			const FWheelStatus& Wheel = Move->GetWheelState(k);
			Touching += Wheel.bInContact;
			Slide += Wheel.bInContact && (Wheel.bIsSkidding || Wheel.bIsSlipping) ? 0.25f : 0.f;
		}
		const float Across = float(FMath::Abs(FVector::DotProduct(Velocity, Car->GetActorRightVector())));
		const float Fast = FMath::Clamp((float(Velocity.Size()) - 250.f) / 500.f, 0.f, 1.f);
		In.Skid = Touching < 2 ? 0.f : Fast * FMath::Clamp(Slide * 0.6f + (Across - 130.f) / 450.f, 0.f, 1.f);
	}
	else
	{
		In.Skid = 0.f;
	}
	In.Radio = Move ? Radio : 0;

	// a blow: the speed changes more than engine or brakes can do
	if (LastPawn.Get() == Pawn && Dt > 0.f && Dt < 0.1f)
	{
		const float Jump = float((Velocity - LastVelocity).Size()) - 2500.f * Dt;
		if (Jump > 120.f)
		{
			In.Bump = FMath::Clamp(Jump / 900.f, 0.1f, 1.f);
		}
	}
	LastVelocity = Velocity;
	LastPawn = Pawn;

	// steps
	if (!Move && FMath::Abs(Velocity.Z) < 50.0)
	{
		const float Pace = float(Velocity.Size2D());
		Walked += Pace * Dt;
		if (Walked > (Pace > 350.f ? 125.f : 75.f))
		{
			Walked = 0.f;
			++In.Steps;
		}
	}

	// weather and time
	const float Night = Weather ? Weather->GetNight() : 0.f, Hour = Weather ? Weather->GetHour() : 12.f;
	const float Rain = Weather && !Weather->GetDay().bSnow ? Weather->GetRainAmount() : 0.f;
	In.Rain = Rain;
	In.Wet = Weather ? Weather->GetWet() : 0.f;
	In.Open = (Weather ? Weather->GetOpen() : 1.f) * (Move ? 0.35f : 1.f);
	In.Hum = (1.f - 0.7f * Night) * (Move ? 0.35f : 0.8f);
	In.Birds = Move ? 0.f : (1.f - Night) * (1.f - Rain);
	const int32 Now = int32(Hour);
	if (Now != LastHour)
	{
		if (LastHour >= 0 && Now >= 7 && Now <= 22 && FVector::Dist2D(At, Church) < 70000.0)
		{
			In.Bells += (Now + 11) % 12 + 1;
		}
		LastHour = Now;
	}

	// the nearest tram that moves
	float Tram = 0.f;
	for (TActorIterator<AGttTram> It(GetWorld()); It; ++It)
	{
		FVector& Before = Trams.FindOrAdd(*It, It->GetActorLocation());
		const double Moved = Dt > 0.f ? FVector::Dist(It->GetActorLocation(), Before) / Dt : 0.0;
		Before = It->GetActorLocation();
		const float Near = 1.f - FMath::Clamp(float(FVector::Dist(Before, Eye)) / 6500.f, 0.f, 1.f);
		Tram = FMath::Max(Tram, Near * Near * FMath::Clamp(float(Moved) / 700.f, 0.12f, 1.f));
	}
	In.Tram = Tram;

	// the nearest police car
	FVector Police;
	float Siren = 0.f;
	if (Traffic && Traffic->GetNearestPolice(Eye, Police))
	{
		const FVector To = Police - Eye;
		Siren = 1.f - FMath::Clamp(float(To.Size()) / 16000.f, 0.f, 1.f);
		In.SirenPan = float(FVector::DotProduct(To.GetSafeNormal2D(), FRotationMatrix(FRotator(0.f, View.Yaw, 0.f)).GetUnitAxis(EAxis::Y)));
	}
	In.Siren = Siren;
	float Blades = 0.f;
	for (TActorIterator<APoliceHelicopter> It(GetWorld()); It; ++It)
	{
		Blades = It->IsThere() ? FMath::Square(1.f - FMath::Clamp(float(FVector::Dist(It->GetActorLocation(), Eye)) / 40000.f, 0.f, 1.f)) : 0.f;
	}
	In.Rotor = Blades;
}
