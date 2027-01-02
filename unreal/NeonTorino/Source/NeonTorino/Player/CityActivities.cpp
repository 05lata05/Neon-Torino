#include "CityActivities.h"

#include "City/CityWeather.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DeliverySystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "LightRing.h"
#include "OnFootPlayer.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogActivities, Log, All);

namespace
{
	const TCHAR* const RecordSlot = TEXT("NeonTorinoRecords");
	constexpr float Feet = 90.f, SaySeconds = 6.f, FlightTime = 0.9f;

	struct FPlace
	{
		const TCHAR* Italian;
		const TCHAR* English;
		double East, South, Up;	   // where the ring lies, metres
		double ToEast, ToSouth, ToUp; // goal, hoop, end of the lane, water
		int32 Price;
		EActivity Kind;		// the game that is played there
		int32 Lengths = 2;	// swimming
		double Water = 0.0; // swimming: metres from the ring to the water
	};
	const FPlace Places[int32(EActivity::Num)] = {
		{TEXT("Kebab da Romo"), TEXT("A kebab at Romo"), -541.67, 761.65, 0.17, 0, 0, 0, 6, EActivity::Kebab},
		{TEXT("Accendi una candela"), TEXT("Light a candle"), 7.83, 42.5, 0.36, 7.0, 40.4, 1.35, 1, EActivity::Candle},
		{TEXT("Cinque rigori"), TEXT("Five penalties"), 246.8, 488.0, 0.1, 246.5, 477.0, 1.1, 0, EActivity::Penalties},
		{TEXT("Cinque tiri liberi"), TEXT("Five free throws"), -843.77, 738.94, 0.1, -840.08, 741.13, 3.05, 0, EActivity::Throws},
		{TEXT("Due vasche"), TEXT("Two lengths"), 274.08, 786.34, 0.72, 255.11, 771.47, 0.66, 0, EActivity::Swim},
		{TEXT("Tuffo dai dieci metri"), TEXT("Dive from ten metres"), 413.5, 736.65, 10.42, 418.0, 738.83, 0.42, 0, EActivity::Dive},
		{TEXT("Leggi per un'ora"), TEXT("Read for an hour"), -812.14, 298.8, 0.12, 0, 0, 0, 0, EActivity::Book},
		{TEXT("Cinquanta metri ad Aquatica"), TEXT("Fifty metres at Aquatica"), 495.50, 598.33, 0.15, 473.32, 643.48, 0.07, 0, EActivity::Swim, 1, 1.6},
		{TEXT("Cento metri alla Torino Nuoto"), TEXT("A hundred metres at Torino Nuoto"), -910.09, 19.04, 0.15, -884.71, 20.03, 0.07, 0, EActivity::Swim, 4, 1.8},
		{TEXT("Tiri liberi in palestra"), TEXT("Free throws in the gym"), -801.38, -238.72, 7.37, -799.35, -242.88, 10.4, 0, EActivity::Throws},
		{TEXT("Sauna"), TEXT("Sauna"), 444.93, 714.98, 0.15, 0, 0, 0, 15, EActivity::Sauna},
		{TEXT("Cinque rigori al Filadelfia"), TEXT("Five penalties at the Filadelfia"), 900.18, 973.90, 0.06, 895.33, 983.78, 1.16, 0, EActivity::Penalties},
	};

	FVector From(const FPlace& P) { return FVector(P.East, P.South, P.Up) * 100.0; }
	FVector To(const FPlace& P) { return FVector(P.ToEast, P.ToSouth, P.ToUp) * 100.0; }
	EActivity KindOf(EActivity A) { return A == EActivity::Num ? A : Places[int32(A)].Kind; }
	bool Aims(EActivity A) { return A == EActivity::Penalties || A == EActivity::Throws || A == EActivity::Dive; }
	float Green(EActivity A) { return A == EActivity::Penalties ? 0.26f : A == EActivity::Throws ? 0.18f : 0.5f; } // width; the dive gives marks
}

ACityActivities::ACityActivities()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereFinder(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	for (int32 i = 0; i < int32(EActivity::Num); ++i)
	{
		UInstancedStaticMeshComponent* Ring = CreateDefaultSubobject<UInstancedStaticMeshComponent>(*FString::Printf(TEXT("Ring%d"), i));
		Ring->SetupAttachment(Root);
		Ring->SetMobility(EComponentMobility::Movable);
		Ring->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ring->SetCastShadow(false);
		Ring->SetStaticMesh(CubeFinder.Object);
		Rings.Add(Ring);
	}
	Ball = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ball"));
	Ball->SetupAttachment(Root);
	Ball->SetMobility(EComponentMobility::Movable);
	Ball->SetStaticMesh(SphereFinder.Object);
	Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ball->SetVisibility(false);
	Keeper = CreateDefaultSubobject<USceneComponent>(TEXT("Keeper"));
	Keeper->SetupAttachment(Root);
	Keeper->SetMobility(EComponentMobility::Movable);
	Flame = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flame"));
	Flame->SetupAttachment(Root);
	Flame->SetMobility(EComponentMobility::Movable);
	Flame->SetLightColor(FLinearColor(1.f, 0.6f, 0.25f));
	Flame->SetIntensityUnits(ELightUnits::Candelas);
	Flame->SetIntensity(0.f);
	Flame->SetAttenuationRadius(600.f);
	Flame->SetCastShadows(false);
}

void ACityActivities::BeginPlay()
{
	Super::BeginPlay();
	const UNeonTorinoRecords* Saved = Cast<UNeonTorinoRecords>(UGameplayStatics::LoadGameFromSlot(RecordSlot, 0));
	Best.Init(0, int32(EActivity::Num));
	for (int32 i = 0; i < Rings.Num(); ++i)
	{
		Best[i] = Saved && Saved->Best.IsValidIndex(i) ? Saved->Best[i] : 0;
		Rings[i]->SetWorldLocation(From(Places[i]) + FVector(0.f, 0.f, 4.f));
		LightRing::Build(*Rings[i], 60.f);
		Rings[i]->SetMaterial(0, LightRing::Light(this, FLinearColor(0.1f, 1.f, 0.75f), 0.f));
	}
	KeeperBody.Build(this, Keeper, 1, 0.f, 0, EWearer::Indoors); // who plays football leaves the coat
	Keeper->SetVisibility(false, true);
	Flame->SetWorldLocation(To(Places[int32(EActivity::Candle)]));
}

FVector ACityActivities::GetPlaceOf(int32 Index) const
{
	return Index >= 0 && Index < int32(EActivity::Num) ? From(Places[Index]) : FVector::ZeroVector;
}

int32 ACityActivities::Rounds() const
{
	return KindOf(Now) == EActivity::Dive ? 1 : 5;
}

bool ACityActivities::GetAim(float& Mark, float& FromHere, float& ToHere) const
{
	if (!IsPlaying() || !Aims(KindOf(Now)))
	{
		return false;
	}
	Mark = Flight >= 0.f ? Aimed : 0.5f + 0.5f * FMath::Sin(Clock * (2.6f + 0.45f * Round));
	const float Half = Green(KindOf(Now)) * 0.5f;
	FromHere = 0.5f - Half;
	ToHere = 0.5f + Half;
	return true;
}

FVector ACityActivities::Target() const
{
	const FPlace& P = Places[int32(Now)];
	const FVector Along = (To(P) - From(P)).GetSafeNormal2D(), Across(-Along.Y, Along.X, 0.0);
	if (KindOf(Now) == EActivity::Penalties)
	{
		// in the corner, or where the keeper is, or over the bar
		return To(P) + Across * (Side * (bIn ? 270.f : 175.f)) + FVector(0.f, 0.f, bIn ? 0.f : FMath::Abs(Aimed - 0.5f) > 0.4f ? 240.f : -20.f);
	}
	return To(P) + (bIn ? FVector::ZeroVector : Along * ((Aimed - 0.5f) * 160.f) + Across * 25.f);
}

bool ACityActivities::Press()
{
	if (IsPlaying())
	{
		if (Aims(KindOf(Now)) && Flight < 0.f)
		{
			Shoot();
		}
		return true;
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	Player = Controller ? Cast<AOnFootPlayer>(Controller->GetPawn()) : nullptr;
	if (Here == EActivity::Num || !Player || !Purse)
	{
		return false;
	}
	const FPlace& P = Places[int32(Here)];
	Last = Here;
	Prize = 0;
	SayTime = SaySeconds;
	bPoor = Purse->GetMoney() < P.Price;
	if (bPoor)
	{
		return true;
	}
	if (P.Price > 0)
	{
		Purse->Pay(P.Price);
	}
	UE_LOG(LogActivities, Log, TEXT("%s"), P.English);
	switch (KindOf(Here))
	{
	case EActivity::Kebab:
		Player->Energy = 180.f;
		Player->Heal(50.f);
		return true;
	case EActivity::Sauna:
		Player->Heal(100.f);
		return true;
	case EActivity::Candle:
		++Candles;
		Flame->SetIntensity(FMath::Min(4.f + 3.f * Candles, 30.f));
		return true;
	case EActivity::Book:
		if (TActorIterator<ACityWeather> Weather(GetWorld()); Weather)
		{
			Weather->SetHour(Weather->GetHour() + 1.f);
		}
		return true;
	default:
		break;
	}
	// a game: the player stays where the game wants them
	Now = Here;
	Round = Score = 0;
	Clock = 0.f;
	Flight = -1.f;
	Swum = Pace = 0.f;
	bLeftNext = true;
	Player->GetCharacterMovement()->StopMovementImmediately();
	Player->GetCharacterMovement()->DisableMovement();
	const float Yaw = float((To(P) - From(P)).Rotation().Yaw);
	Player->SetActorLocationAndRotation(From(P) + FVector(0.f, 0.f, Feet), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Eyes = Player->GetController())
	{
		Eyes->SetControlRotation(FRotator(KindOf(Now) == EActivity::Dive ? -25.f : -8.f, Yaw, 0.f));
	}
	if (KindOf(Now) == EActivity::Penalties)
	{
		const FPlace& Goal = Places[int32(Now)];
		const FVector Out = (From(Goal) - To(Goal)).GetSafeNormal2D();
		Keeper->SetWorldLocationAndRotation(FVector(Goal.ToEast, Goal.ToSouth, Goal.Up) * 100 + Out * 40, FRotator(0.f, Out.Rotation().Yaw, 0.f));
	}
	Keeper->SetVisibility(KindOf(Now) == EActivity::Penalties, true);
	return true;
}

void ACityActivities::Shoot()
{
	float A = 0.f, B = 0.f;
	GetAim(Aimed, A, B);
	bIn = Aimed >= A && Aimed <= B;
	Side = FMath::RandBool() ? 1 : -1;
	Flight = 0.f;
	if (KindOf(Now) == EActivity::Dive)
	{
		Score = FMath::Clamp(FMath::RoundToInt(10.f - FMath::Abs(Aimed - 0.5f) * 20.f), 0, 10); // the mark of the jury
	}
	else
	{
		Score += bIn ? 1 : 0;
	}
}

void ACityActivities::Stroke(bool bLeft)
{
	if (KindOf(Now) == EActivity::Swim && bLeft == bLeftNext)
	{
		bLeftNext = !bLeftNext;
		Pace = FMath::Min(Pace + 38.f, 230.f); // cm/s
	}
}

void ACityActivities::Swim(float DeltaSeconds)
{
	const FPlace& P = Places[int32(Now)];
	const FVector B = To(P), Ring(P.East * 100, P.South * 100, P.ToUp * 100), A = Ring + (B - Ring).GetSafeNormal2D() * (P.Water * 100.0);
	const float Length = float(FVector::Dist2D(A, B));
	Pace = FMath::Max(Pace - Pace * 0.55f * DeltaSeconds, 0.f);
	Swum += Pace * DeltaSeconds;
	const int32 Lap = FMath::Min(int32(Swum / Length), P.Lengths - 1);
	const bool bBack = Lap % 2 == 1;
	const float Done = FMath::Clamp(Swum / Length - Lap, 0.f, 1.f), At = bBack ? 1.f - Done : Done;
	const float Yaw = float((bBack ? A - B : B - A).Rotation().Yaw);
	const FVector Spot = FMath::Lerp(A, B, double(At)) + (B - A).GetSafeNormal2D() * 60.0;
	// lying in the water, a little roll with every stroke
	Player->SetActorLocationAndRotation(Spot, FRotator(-82.f, Yaw, FMath::Sin(Swum * 0.02f) * 14.f), false, nullptr, ETeleportType::TeleportPhysics);
	if (Swum >= P.Lengths * Length)
	{
		Score = FMath::Max(1, FMath::RoundToInt(Clock * 10.f));
		Finish();
	}
}

void ACityActivities::Finish()
{
	const int32 K = int32(Now);
	const bool bTime = KindOf(Now) == EActivity::Swim;
	const bool bRecord = bTime ? Best[K] == 0 || Score < Best[K] : Score > Best[K];
	if (bRecord)
	{
		Prize = bTime ? 30 : (Score - Best[K]) * (KindOf(Now) == EActivity::Dive ? 5 : 10);
		Best[K] = Score;
		Purse->Earn(Prize);
		if (UNeonTorinoRecords* Saved = Cast<UNeonTorinoRecords>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoRecords::StaticClass())))
		{
			Saved->Best = Best;
			UGameplayStatics::SaveGameToSlot(Saved, RecordSlot, 0);
		}
	}
	UE_LOG(LogActivities, Log, TEXT("%s: %d, best %d, prize %d"), Places[K].English, Score, Best[K], Prize);
	LetGo();
}

void ACityActivities::LetGo()
{
	if (IsValid(Player))
	{
		const FPlace& P = Places[int32(Now)];
		Player->SetActorLocationAndRotation(From(P) + FVector(0.f, 0.f, Feet), FRotator(0.f, Player->GetActorRotation().Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
		Player->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	}
	Last = Now;
	Now = EActivity::Num;
	SayTime = SaySeconds;
	Flight = -1.f;
	Ball->SetVisibility(false);
	Keeper->SetVisibility(false, true);
}

void ACityActivities::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SayTime = FMath::Max(0.f, SayTime - DeltaSeconds);
	if (!Purse)
	{
		if (TActorIterator<ADeliverySystem> It(GetWorld()); It)
		{
			Purse = *It;
		}
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	Here = EActivity::Num;
	if (!IsPlaying())
	{
		if (Pawn && Pawn->IsA(AOnFootPlayer::StaticClass()))
		{
			for (int32 i = 0; i < int32(EActivity::Num); ++i)
			{
				const FVector D = Pawn->GetActorLocation() - From(Places[i]);
				if (D.Size2D() < Radius && FMath::Abs(D.Z - Feet) < 150.f)
				{
					Here = EActivity(i);
				}
			}
		}
		return;
	}
	if (Pawn != Player || !IsValid(Player))
	{
		LetGo(); // went back to a car
		return;
	}
	Clock += DeltaSeconds;
	if (KindOf(Now) == EActivity::Swim)
	{
		if (Controller->WasInputKeyJustPressed(EKeys::A))
		{
			Stroke(true);
		}
		if (Controller->WasInputKeyJustPressed(EKeys::D))
		{
			Stroke(false);
		}
		Swim(DeltaSeconds);
		return;
	}
	const FPlace& P = Places[int32(Now)];
	const FVector Along = (To(P) - From(P)).GetSafeNormal2D();
	if (KindOf(Now) == EActivity::Dive)
	{
		if (Flight >= 0.f)
		{
			// free fall with two somersaults, then under the water for a moment
			Flight += DeltaSeconds;
			const float Fall = 1.55f, T = FMath::Min(Flight / Fall, 1.f);
			const FVector Start = From(P) + FVector(0.f, 0.f, Feet);
			FVector Spot = FMath::Lerp(Start, To(P), double(T));
			Spot.Z = Start.Z + 260.f * Flight - 490.f * Flight * Flight;
			Spot.Z = FMath::Max(Spot.Z, To(P).Z - 90.f);
			Player->SetActorLocationAndRotation(Spot, FRotator(-720.f * T - 90.f * T, Along.Rotation().Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
			if (Flight > Fall + 1.2f)
			{
				Finish();
			}
		}
		return;
	}
	// penalties and free throws
	const bool bFoot = KindOf(Now) == EActivity::Penalties;
	const FVector Across(-Along.Y, Along.X, 0.0);
	const FVector Rest = From(P) + (bFoot ? Along * 60.0 + FVector(0.f, 0.f, 11.f) : Along * 35.0 + FVector(0.f, 0.f, 205.f));
	Ball->SetVisibility(true);
	Ball->SetWorldScale3D(FVector(bFoot ? 0.22f : 0.24f));
	const FVector Line(To(P).X, To(P).Y, P.Up * 100);
	float Leap = 0.f;
	if (Flight >= 0.f)
	{
		Flight += DeltaSeconds;
		const float T = FMath::Min(Flight / FlightTime, 1.f);
		FVector Spot = FMath::Lerp(Rest, Target(), double(T));
		Spot.Z += (bFoot ? 60.f : 190.f) * 4.f * T * (1.f - T);
		if (Flight > FlightTime) // down through the net
		{
			Spot.Z = FMath::Max(Spot.Z - 490.f * FMath::Square(Flight - FlightTime), P.Up * 100 + 11.f);
		}
		Ball->SetWorldLocation(Spot);
		Ball->AddLocalRotation(FRotator(-500.f * DeltaSeconds, 0.f, 0.f));
		Leap = FMath::Min(Flight / 0.6f, 1.f);
		if (Flight > FlightTime + 0.9f)
		{
			Flight = -1.f;
			if (++Round >= Rounds())
			{
				Finish();
				return;
			}
		}
	}
	else
	{
		Ball->SetWorldLocation(Rest);
	}
	if (bFoot)
	{
		const float Way = bIn ? -Side : Side; // beaten: the wrong corner
		Keeper->SetWorldLocationAndRotation(Line + Along * -40.0 + Across * (Way * 130.f * Leap) + FVector(0.f, 0.f, 55.f * FMath::Sin(Leap * PI * 0.8f)),
			FRotator(0.f, float((-Along).Rotation().Yaw), Way * 68.f * Leap));
		KeeperBody.Swing(Clock * 60.f, Leap > 0.f ? 1.4f : 0.3f);
	}
}

FString ACityActivities::GetWords(bool bItalian) const
{
	auto Seconds = [](int32 Tenths) { return FString::Printf(TEXT("%d.%d s"), Tenths / 10, Tenths % 10); };
	if (IsPlaying())
	{
		if (KindOf(Now) == EActivity::Swim)
		{
			return FString::Printf(TEXT("%s   %s"), bItalian ? TEXT("A e D, a turno: nuota!") : TEXT("A and D in turn: swim!"), *Seconds(int32(Clock * 10.f)));
		}
		const TCHAR* const How = bItalian ? TEXT("F quando il segno \u00E8 nel verde") : TEXT("F when the mark is in the green");
		return KindOf(Now) == EActivity::Dive ? FString(How) : FString::Printf(TEXT("%s   %d/%d   %s %d"), How, FMath::Min(Round + 1, Rounds()), Rounds(), bItalian ? TEXT("segnati") : TEXT("scored"), Score);
	}
	if (SayTime > 0.f && Last != EActivity::Num)
	{
		if (bPoor)
		{
			return bItalian ? TEXT("Non hai abbastanza soldi") : TEXT("Not enough money");
		}
		switch (KindOf(Last))
		{
		case EActivity::Kebab:
			return bItalian ? TEXT("Buono! Per tre minuti corri pi\u00F9 forte") : TEXT("Tasty! For three minutes you run faster");
		case EActivity::Sauna:
			return bItalian ? TEXT("Che caldo! Ora stai benissimo") : TEXT("So hot! Now you feel great");
		case EActivity::Candle:
			return bItalian ? TEXT("Hai acceso una candela") : TEXT("You lit a candle");
		case EActivity::Book:
			return bItalian ? TEXT("Un bel libro: \u00E8 passata un'ora") : TEXT("A good book: an hour has gone by");
		default:
			break;
		}
		const int32 K = int32(Last);
		const FString Mine = KindOf(Last) == EActivity::Swim ? Seconds(Score) : KindOf(Last) == EActivity::Dive ? FString::Printf(TEXT("%d/10"), Score) : FString::Printf(TEXT("%d/5"), Score);
		const FString Top = KindOf(Last) == EActivity::Swim ? Seconds(Best[K]) : FString::FromInt(Best[K]);
		return Prize > 0 ? FString::Printf(TEXT("%s: %s   %s  +\u20AC %d"), bItalian ? Places[K].Italian : Places[K].English, *Mine, bItalian ? TEXT("record!") : TEXT("a record!"), Prize)
						 : FString::Printf(TEXT("%s: %s   (%s %s)"), bItalian ? Places[K].Italian : Places[K].English, *Mine, bItalian ? TEXT("record") : TEXT("best"), *Top);
	}
	if (Here != EActivity::Num)
	{
		const FPlace& P = Places[int32(Here)];
		return FString::Printf(TEXT("F: %s"), bItalian ? P.Italian : P.English) + (P.Price > 0 ? FString::Printf(TEXT("  \u20AC %d"), P.Price) : FString());
	}
	return FString();
}
