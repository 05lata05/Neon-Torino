#include "RoofTrack.h"

#include "DeliverySystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NeonTorinoPawn.h"

DEFINE_LOG_CATEGORY_STATIC(LogRoofTrack, Log, All);

namespace
{
	const TCHAR* const TrackSlot = TEXT("NeonTorinoRoofTrack");
	// the same numbers as art/tools/build_lingotto.py: pivot, front (east side), centres of the curves from the pivot, metres
	const FVector2D Pivot(1466.2, 1598.0), Front(0.9311, 0.3647), Along(0.3647, -0.9311);
	constexpr double South = 48.0 - 280.0, North = 475.0 - 280.0, Radius = 28.0, Line = 300.0 - 280.0, Roof = 28.45;
	constexpr double Straight = North - South, Bend = UE_DOUBLE_PI * Radius, Lap = 2.0 * (Straight + Bend);
	constexpr float Times[] = {65.f, 50.f, 42.f}; // bronze, silver, gold
	constexpr int32 Prizes[] = {200, 400, 800};
	constexpr float SaySeconds = 6.f;

	// metres along the lap from the south end of the west straight, going north first; false: not on the track
	bool Where(const FVector& At, double& Metres)
	{
		const FVector2D P = FVector2D(At.X, At.Y) * 0.01 - Pivot;
		const double S = P | Along, Y = -(P | Front), Z = At.Z * 0.01;
		if (Z < Roof - 0.5 || Z > Roof + 10.0 || FMath::Abs(Y) > 37.0)
		{
			return false;
		}
		if (S > North || S < South)
		{
			const double C = S > North ? North : South, R = FVector2D::Distance(FVector2D(S, Y), FVector2D(C, 0.0));
			if (R < 18.0 || R > 37.0)
			{
				return false;
			}
			const double Turn = FMath::Atan2(FMath::Abs(S - C), S > North ? Y : -Y) * Radius; // from where the curve begins
			Metres = S > North ? Straight + Turn : 2.0 * Straight + Bend + Turn;
			return true;
		}
		if (FMath::Abs(Y) < 16.0)
		{
			return false;
		}
		Metres = Y > 0.0 ? S - South : Straight + Bend + (North - S);
		return true;
	}

	FString Time(float Seconds) { return FString::Printf(TEXT("%d:%04.1f"), int32(Seconds) / 60, FMath::Fmod(Seconds, 60.f)); }
}

ARoofTrack::ARoofTrack()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ARoofTrack::BeginPlay()
{
	Super::BeginPlay();
	if (const UNeonTorinoRoofTrack* Saved = Cast<UNeonTorinoRoofTrack>(UGameplayStatics::LoadGameFromSlot(TrackSlot, 0)))
	{
		Best = Saved->Best;
		Medals = Saved->Medals;
	}
}

FTransform ARoofTrack::GetPoint(float Metres) const
{
	double M = FMath::Fmod(Metres + (Line - South) + 10.0 * Lap, Lap);
	FVector2D P, D;
	if (M < Straight)
	{
		P = FVector2D(South + M, Radius);
		D = FVector2D(1.0, 0.0);
	}
	else if (M < Straight + Bend)
	{
		const double A = (M - Straight) / Radius;
		P = FVector2D(North + Radius * FMath::Sin(A), Radius * FMath::Cos(A));
		D = FVector2D(FMath::Cos(A), -FMath::Sin(A));
	}
	else if (M < 2.0 * Straight + Bend)
	{
		P = FVector2D(North - (M - Straight - Bend), -Radius);
		D = FVector2D(-1.0, 0.0);
	}
	else
	{
		const double A = (M - 2.0 * Straight - Bend) / Radius;
		P = FVector2D(South - Radius * FMath::Sin(A), -Radius * FMath::Cos(A));
		D = FVector2D(-FMath::Cos(A), FMath::Sin(A));
	}
	const FVector2D At = Pivot + Along * P.X - Front * P.Y, Way = Along * D.X - Front * D.Y;
	return FTransform(FRotator(0.0, FMath::RadiansToDegrees(FMath::Atan2(Way.Y, Way.X)), 0.0), FVector(At.X * 100.0, At.Y * 100.0, Roof * 100.0));
}

void ARoofTrack::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SayTime = FMath::Max(0.f, SayTime - DeltaSeconds);
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const ANeonTorinoPawn* Car = Controller ? Cast<ANeonTorinoPawn>(Controller->GetPawn()) : nullptr;
	double Metres = 0.0;
	const bool bWasOn = bOn;
	bOn = Car && Where(Car->GetActorLocation(), Metres);
	if (!bOn)
	{
		Clock = -1.f; // off the track, on foot: the lap does not count
		return;
	}
	const float Now = float(FMath::Fmod(Metres - (Line - South) + Lap, Lap)); // from the line
	const float Step = float(FMath::Fmod(Now - Before + 1.5 * Lap, Lap) - 0.5 * Lap);
	Before = Now;
	if (!bWasOn || FMath::Abs(Step) > 20.f)
	{
		Clock = -1.f;
		return;
	}
	const bool bLine = Step > 0.f ? Now < Step : Step < 0.f && Now - Step >= float(Lap);
	if (Clock >= 0.f)
	{
		Clock += DeltaSeconds;
		Gone += Step;
		if (bLine && FMath::Abs(Gone) > float(Lap) * 0.98f)
		{
			Finish();
		}
		else if (!bLine || FMath::Abs(Gone) < 20.f)
		{
			return;
		}
	}
	if (bLine)
	{
		Clock = Gone = 0.f;
	}
}

void ARoofTrack::Finish()
{
	Last = Clock;
	Prize = 0;
	SayTime = SaySeconds;
	const bool bRecord = Best <= 0.f || Last < Best;
	Best = bRecord ? Last : Best;
	int32 Won = 0;
	while (Won < 3 && Last <= Times[Won])
	{
		++Won;
	}
	for (; Medals < Won; ++Medals)
	{
		Prize += Prizes[Medals];
	}
	if (TActorIterator<ADeliverySystem> Purse(GetWorld()); Purse && Prize > 0)
	{
		Purse->Earn(Prize);
	}
	if (UNeonTorinoRoofTrack* Saved = Cast<UNeonTorinoRoofTrack>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoRoofTrack::StaticClass())))
	{
		Saved->Best = Best;
		Saved->Medals = Medals;
		UGameplayStatics::SaveGameToSlot(Saved, TrackSlot, 0);
	}
	UE_LOG(LogRoofTrack, Log, TEXT("Lap of the roof: %.1f s, best %.1f, prize %d"), Last, Best, Prize);
}

FString ARoofTrack::GetWords(bool bItalian) const
{
	if (SayTime > 0.f)
	{
		FString Words = FString::Printf(TEXT("%s %s"), bItalian ? TEXT("Giro del Lingotto:") : TEXT("Lap of the Lingotto:"), *Time(Last));
		if (Last <= Best)
		{
			Words += bItalian ? TEXT("  record!") : TEXT("  best time!");
		}
		return Prize > 0 ? Words + FString::Printf(TEXT("  +\u20AC %d"), Prize) : Words;
	}
	if (Clock >= 0.f)
	{
		return FString::Printf(TEXT("%s  %s"), bItalian ? TEXT("Pista sul tetto") : TEXT("Roof track"), *Time(Clock));
	}
	if (!bOn)
	{
		return FString();
	}
	if (Medals < 3)
	{
		return FString::Printf(TEXT("%s %s  \u20AC %d"), bItalian ? TEXT("Passa sulla linea bianca: un giro in") : TEXT("Cross the white line: a lap in"), *Time(Times[Medals]), Prizes[Medals]);
	}
	return FString::Printf(TEXT("%s %s"), bItalian ? TEXT("Record del tetto:") : TEXT("Best lap of the roof:"), *Time(Best));
}
