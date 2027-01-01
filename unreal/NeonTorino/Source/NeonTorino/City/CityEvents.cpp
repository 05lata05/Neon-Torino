#include "CityEvents.h"

#include "CityWeather.h"
#include "Components/CapsuleComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "SantaRitaData.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityEvents, Log, All);

namespace
{
	constexpr float Half = 86.f;	  // of a person's capsule
	constexpr double Pass = 1.7;	  // seconds the ball stays with a player
	constexpr double Near = 13000.0; // cm: from here people are there
	// metres east and south of the origin
	const FVector2D MarketFrom(-157.0, 137.5), MarketTo(-96.0, 168.5), Lawn(624.0, 11.0), Gate(266.0, 352.0);
	constexpr int32 StallsInARow = 16;

	// the round of those who run: 1.7 km on the real paths of piazza d'Armi
	const FVector2D Park(640.0, -60.0);
	const FVector2D Round[] = {
		{788, -52}, {794, -56}, {803, -66}, {824, -73}, {837, -68}, {856, -52}, {744, 182}, {733, 177}, {723, 171},
		{724, 166}, {721, 160}, {596, 89}, {584, 88}, {575, 93}, {569, 90}, {566, 86}, {541, -25}, {535, -35},
		{525, -44}, {509, -52}, {498, -55}, {450, -54}, {449, -60}, {466, -94}, {464, -99}, {456, -106}, {496, -185},
		{513, -219}, {522, -215}, {540, -212}, {551, -203}, {548, -201}, {547, -195}, {547, -169}, {545, -165}, {551, -163},
		{562, -163}, {572, -168}, {568, -169}, {564, -175}, {563, -179}, {566, -186}, {576, -194}, {592, -199}, {614, -213},
		{625, -228}, {628, -236}, {629, -255}, {626, -263}, {612, -280}, {610, -287}, {612, -305}, {812, -209}, {850, -189},
		{849, -182}, {834, -169}, {811, -174}, {797, -169}, {785, -158}, {779, -147}, {777, -136}, {778, -120}, {788, -94},
		{787, -89}, {784, -86}, {786, -80}, {784, -73}, {778, -69}, {775, -68}, {768, -71}, {766, -68}, {766, -64},
		{768, -60}, {786, -48}};

	// the place after so many metres of the round, and the way it goes there
	FVector2D OnRound(double S, FVector2D& Along)
	{
		static const double Whole = []
		{
			double Sum = 0.0;
			for (int32 i = 0; i < UE_ARRAY_COUNT(Round); ++i)
			{
				Sum += FVector2D::Distance(Round[i], Round[(i + 1) % UE_ARRAY_COUNT(Round)]);
			}
			return Sum;
		}();
		S = FMath::Fmod(S, Whole);
		S = S < 0.0 ? S + Whole : S;
		for (int32 i = 0; i < UE_ARRAY_COUNT(Round); ++i)
		{
			const FVector2D &A = Round[i], &B = Round[(i + 1) % UE_ARRAY_COUNT(Round)];
			const double Long = FVector2D::Distance(A, B);
			if (S <= Long)
			{
				Along = (B - A) / Long;
				return A + Along * S;
			}
			S -= Long;
		}
		Along = FVector2D(1.0, 0.0);
		return Round[0];
	}

	UStaticMesh* Life(const TCHAR* Name)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Life/SM_Life_%s.SM_Life_%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	FVector Place(const FVector2D& M, double Z) { return FVector(M.X * 100.0, M.Y * 100.0, Z); }

	// a stall: its place, and the way its customers are
	FVector StallAt(int32 Row, int32 K, FVector& Front)
	{
		const FVector2D Along = (MarketTo - MarketFrom).GetSafeNormal(), Side(-Along.Y, Along.X);
		const FVector2D At = FMath::Lerp(MarketFrom, MarketTo, (K + 0.5) / StallsInARow) + Side * (Row ? 3.4 : -3.4);
		Front = FVector(Side * (Row ? -1.0 : 1.0), 0.0);
		return Place(At, 5.0);
	}
}

ACityEvents::ACityEvents()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	for (int32 i = 0; i < NumPeople; ++i)
	{
		UCapsuleComponent* C = CreateDefaultSubobject<UCapsuleComponent>(*FString::Printf(TEXT("Stand%d"), i));
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		C->InitCapsuleSize(26.f, Half);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Stands.Add(C);
	}
}

void ACityEvents::BeginPlay()
{
	Super::BeginPlay();
	for (int32 i = 0; i < NumPeople; ++i)
	{
		People.AddDefaulted_GetRef().Build(this, Stands[i], i % FWalkingBody::NumLooks, -Half, i * 5 + 2);
		Stands[i]->SetVisibility(false, true);
	}
	Was.SetNum(NumPeople);
	Walked.SetNumZeroed(NumPeople);
	auto Make = [this](UStaticMesh* Mesh, bool bCollision)
	{
		UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		C->SetupAttachment(Root);
		C->SetStaticMesh(Mesh);
		C->SetCollisionProfileName(bCollision ? TEXT("BlockAll") : TEXT("NoCollision"));
		C->SetCullDistances(30000, 36000);
		C->RegisterComponent();
		return C;
	};
	Stalls.Add(Make(Life(TEXT("Stall_Fruit")), true));
	Stalls.Add(Make(Life(TEXT("Stall_Clothes")), true));
	Stalls.Add(Make(Life(TEXT("Stall_Flowers")), true));
	Stalls.Add(Make(Life(TEXT("Stall_Cheese")), true));
	Stalls.Add(Make(Life(TEXT("Stall_House")), true));
	Lights = Make(Life(TEXT("Lights")), false);
	auto Loose = [this](UStaticMesh* Mesh)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetVisibility(false);
		C->RegisterComponent();
		return C;
	};
	Ball = Loose(Life(TEXT("Football")));
	for (int32 i = 0; i < 4; ++i)
	{
		Coats.Add(Loose(Life(TEXT("Backpack")))); // two bags for each goal
		Coats[i]->SetWorldLocationAndRotation(Place(Lawn + FVector2D(i < 2 ? -17.0 : 17.0, i % 2 ? 2.0 : -2.0), 48.0), FRotator(0.f, 70.f * i, 0.f));
	}
}

bool ACityEvents::IsOn(EHappening What) const
{
	if (!Weather)
	{
		return false;
	}
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour(), T = Weather->GetTemperature();
	switch (What)
	{
	case EHappening::Market:
		return CityCalendar::IsMarket(Day, Hour);
	case EHappening::Football:
	{
		// after work, in the afternoon on free days; not in the rain, the frost, the great heat or the dark
		const bool bFree = CityCalendar::IsFeast(Day) || Day.Weekday == 5;
		const float From = (bFree ? 14.5f : 16.f) + 1.5f * CityCalendar::Chance(Day.Index, 0, 20) + (Day.Month >= 6 && Day.Month <= 8 ? 2.f : 0.f);
		return Hour >= From && Hour < From + 2.2f && Weather->GetRainAmount() < 0.1f && T > 5.f && T < 32.f && Weather->GetNight() < 0.5f &&
			CityCalendar::Chance(Day.Index, 0, 21) < (bFree ? 0.9f : 0.6f);
	}
	case EHappening::Supporters:
		return CityCalendar::IsMatch(Day) && ((Hour > CityCalendar::Kickoff() - 2.f && Hour < CityCalendar::Kickoff()) || (Hour > CityCalendar::Kickoff() + 1.8f && Hour < CityCalendar::Kickoff() + 2.6f));
	default:
		return false;
	}
}

FVector ACityEvents::BallAt(double T) const
{
	const int32 K = int32(T / Pass), Day = Weather ? Weather->GetDay().Index : 0;
	auto Holder = [Day](int32 Turn) { return FMath::Min(Players - 1, int32(CityCalendar::Chance(Day, Turn, 22) * Players)); };
	auto Home = [Day](int32 Who, int32 Turn)
	{
		const double Team = Who < Players / 2 ? -1.0 : 1.0;
		const int32 N = Who % (Players / 2);
		// the keepers stay, the others spread and wander
		const FVector2D Base = N == 0 ? FVector2D(15.5 * Team, 0.0) : FVector2D(Team * (N < 3 ? 7.0 : -3.0), N % 2 ? -7.0 : 7.0);
		return N == 0 ? Base : Base + FVector2D(CityCalendar::Chance(Day, Turn / 3 * 16 + Who, 23) - 0.5, CityCalendar::Chance(Day, Turn / 3 * 16 + Who, 24) - 0.5) * 9.0;
	};
	const double Part = FMath::Clamp((T / Pass - K) * 1.6 - 0.6, 0.0, 1.0); // held, then passed
	const FVector2D At = FMath::Lerp(Home(Holder(K), K), Home(Holder(K + 1), K + 1), Part);
	return Place(Lawn + At, 17.0 + 60.0 * FMath::Sin(Part * PI) * CityCalendar::Chance(Day, K, 25));
}

FVector ACityEvents::PlayerAt(int32 Index, double T) const
{
	const int32 Day = Weather ? Weather->GetDay().Index : 0;
	const double Team = Index < Players / 2 ? -1.0 : 1.0;
	const int32 N = Index % (Players / 2);
	auto Spot = [&](int32 Turn)
	{
		const FVector2D Base = N == 0 ? FVector2D(15.5 * Team, 0.0) : FVector2D(Team * (N < 3 ? 7.0 : -3.0), N % 2 ? -7.0 : 7.0);
		return N == 0 ? Base : Base + FVector2D(CityCalendar::Chance(Day, Turn * 16 + Index, 23) - 0.5, CityCalendar::Chance(Day, Turn * 16 + Index, 24) - 0.5) * 9.0;
	};
	const double Long = T / (Pass * 3.0);
	const int32 K = int32(Long);
	const double Part = FMath::SmoothStep(0.65, 1.0, Long - K); // stays a while, then runs to the next spot
	const FVector2D Free = FMath::Lerp(Spot(K), Spot(K + 1), Part);
	const FVector Now3 = BallAt(T);
	const FVector2D BallIs = FVector2D(Now3.X, Now3.Y) / 100.0 - Lawn;
	// everyone leans towards the ball
	const FVector2D At = FMath::Lerp(Free, BallIs, N == 0 ? 0.06 : 0.16);
	return Place(Lawn + At, 6.0 + Half);
}

void ACityEvents::HangLights()
{
	// across the streets where people go shopping, from house to house
	FSantaRitaData Data;
	if (!Data.Load(GetWorld()))
	{
		return;
	}
	const TSharedPtr<FJsonObject>* Graph = nullptr;
	if (!Data.Root->TryGetObjectField(TEXT("roadGraph"), Graph))
	{
		return;
	}
	const TArray<TSharedPtr<FJsonValue>>& Nodes = Data.Array(TEXT("roadGraph"), TEXT("nodes"));
	const TArray<TSharedPtr<FJsonValue>>& Streets = Data.Array(TEXT("roadGraph"), TEXT("streets"));
	TSet<int32> Shopping;
	for (int32 i = 0; i < Streets.Num(); ++i)
	{
		FString Name;
		if (Streets[i]->AsObject().IsValid() && Streets[i]->AsObject()->TryGetStringField(TEXT("name"), Name))
		{
			for (const TCHAR* One : {TEXT("Via Tripoli"), TEXT("Via Barletta"), TEXT("Via Gorizia"), TEXT("Via San Marino"), TEXT("Corso Orbassano"), TEXT("Via Filadelfia"), TEXT("Via Boston")})
			{
				if (Name == One)
				{
					Shopping.Add(i);
				}
			}
		}
	}
	TArray<FTransform> Hung;
	TSet<FIntPoint> Done;
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		if (E.Num() < 3 || !Shopping.Contains(int32(E[2]->AsNumber())))
		{
			continue;
		}
		const int32 A = int32(E[0]->AsNumber()), B = int32(E[1]->AsNumber());
		const FIntPoint Key(FMath::Min(A, B), FMath::Max(A, B));
		double AE = 0, AS = 0, BE = 0, BS = 0;
		if (Done.Contains(Key) || !Nodes.IsValidIndex(A) || !Nodes.IsValidIndex(B) || !FSantaRitaData::ReadPoint(Nodes[A], AE, AS) || !FSantaRitaData::ReadPoint(Nodes[B], BE, BS))
		{
			continue;
		}
		Done.Add(Key);
		const FVector P = Data.ToWorld(AE, AS, 7.0), Q = Data.ToWorld(BE, BS, 7.0);
		const double Length = FVector::Dist(P, Q);
		const FVector Along = (Q - P).GetSafeNormal(), Side(-Along.Y, Along.X, 0.0);
		for (double S = 1500.0; S < Length - 1200.0; S += 2400.0)
		{
			const FVector At = P + Along * S;
			FHitResult Left, Right;
			const FCollisionObjectQueryParams Walls(ECC_WorldStatic);
			if (GetWorld()->LineTraceSingleByObjectType(Left, At, At - Side * 1500.0, Walls) && GetWorld()->LineTraceSingleByObjectType(Right, At, At + Side * 1500.0, Walls))
			{
				const double Gap = FVector::Dist(Left.ImpactPoint, Right.ImpactPoint);
				if (Gap > 900.0 && Gap < 2600.0)
				{
					Hung.Add(FTransform(Along.Rotation(), (Left.ImpactPoint + Right.ImpactPoint) * 0.5, FVector(1.0, Gap / 1400.0, 1.0)));
				}
			}
		}
	}
	Lights->AddInstances(Hung, false, true);
	UE_LOG(LogCityEvents, Log, TEXT("City events: %d strings of Christmas lights"), Hung.Num());
}

int32 ACityEvents::WantRunners(const FVector& Eye) const
{
	if (FVector::Dist2D(Place(Park, 0.0), Eye) > 38000.0)
	{
		return 0;
	}
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour(), T = Weather->GetTemperature();
	const bool bFree = CityCalendar::IsFeast(Day) || Day.Weekday == 5;
	auto Bump = [Hour](float At, float Wide) { return FMath::Exp(-FMath::Square((Hour - At) / Wide)); };
	const bool bHot = Day.Month >= 6 && Day.Month <= 8; // earlier in the morning, later in the evening
	float Many = bFree ? Bump(bHot ? 8.5f : 10.5f, 1.8f) + 0.6f * Bump(bHot ? 19.5f : 16.f, 1.6f)
					   : 0.6f * Bump(bHot ? 6.8f : 7.3f, 0.9f) + 0.35f * Bump(13.2f, 0.8f) + Bump(bHot ? 19.8f : 18.4f, 1.5f);
	Many *= T < 2.f ? 0.4f : T > 30.f ? 0.25f : 1.f;
	Many *= 1.f - 0.85f * FMath::Min(1.f, Weather->GetRainAmount() * 2.f);
	Many *= 0.75f + 0.5f * CityCalendar::Chance(Day.Index, 0, 40);
	return FMath::RoundToInt32(FMath::Min(1.f, Many) * NumPeople);
}

// each one always keeps the same pace and side, some the other way round
void ACityEvents::Run(float DeltaSeconds)
{
	for (int32 i = NumPeople - Runners; i < NumPeople; ++i)
	{
		const bool bWalks = i % 5 == 0;
		const double Pace = bWalks ? 1.55 : 2.5 + 1.1 * CityCalendar::Chance(i, 0, 41), Way = i % 3 ? 1.0 : -1.0;
		FVector2D Along;
		const FVector2D At = OnRound(Way * Pace * Clock + 1742.0 * CityCalendar::Chance(SeenDay, i, 42), Along);
		Along *= Way;
		const FVector2D Side(-Along.Y, Along.X);
		const FVector2D P = At + Side * (0.2 + 0.5 * CityCalendar::Chance(i, 0, 43)); // each on the right
		Move(i, Place(P, 6.0 + Half), float(FMath::RadiansToDegrees(FMath::Atan2(Along.Y, Along.X))), DeltaSeconds);
	}
}

void ACityEvents::SetUp(EHappening What)
{
	Now = What;
	const int32 Count = What == EHappening::None ? 0 : What == EHappening::Football ? Players : NumPeople;
	Runners = FMath::Min(Runners, NumPeople - Count);
	for (int32 i = 0; i < NumPeople; ++i)
	{
		const bool bHere = i < Count || i >= NumPeople - Runners;
		Stands[i]->SetVisibility(bHere, true);
		Stands[i]->SetCollisionEnabled(bHere ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		Stands[i]->SetCollisionProfileName(bHere ? TEXT("BlockAllDynamic") : TEXT("NoCollision"));
		Was[i] = FVector::ZeroVector;
	}
	Ball->SetVisibility(What == EHappening::Football);
	for (UStaticMeshComponent* Coat : Coats)
	{
		Coat->SetVisibility(What == EHappening::Football);
	}
	if (What != EHappening::None)
	{
		UE_LOG(LogCityEvents, Log, TEXT("City events: %s"), What == EHappening::Market ? TEXT("market") : What == EHappening::Football ? TEXT("football") : TEXT("supporters"));
	}
}

void ACityEvents::Move(int32 Index, const FVector& At, float Yaw, float DeltaSeconds, float Fast)
{
	const double Step = Was[Index].IsZero() ? 0.0 : FVector::Dist2D(Was[Index], At);
	const float Speed = DeltaSeconds > 0.f ? float(Step / DeltaSeconds) : 0.f;
	Was[Index] = At;
	Walked[Index] += float(Step) * (Speed > 200.f ? 0.68f : 1.f);
	float Turn = Yaw;
	const float Before = float(Stands[Index]->GetComponentRotation().Yaw);
	Turn = Before + FMath::Clamp(FMath::FindDeltaAngleDegrees(Before, Turn), -420.f * DeltaSeconds, 420.f * DeltaSeconds);
	Stands[Index]->SetWorldLocationAndRotation(At, FRotator(0.f, Turn, 0.f));
	People[Index].Swing(Walked[Index], FMath::Clamp(Speed / 130.f, 0.f, 1.6f) * Fast);
}

void ACityEvents::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Clock += DeltaSeconds;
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
	if (!Pawn)
	{
		return;
	}
	const FCityDay& Day = Weather->GetDay();
	const FVector Eye = Pawn->GetActorLocation();
	if ((NextLook -= DeltaSeconds) <= 0.f)
	{
		NextLook = 0.7f;
		const bool bMarket = IsOn(EHappening::Market);
		if (bMarket != bMarketUp)
		{
			bMarketUp = bMarket;
			for (UHierarchicalInstancedStaticMeshComponent* One : Stalls)
			{
				One->ClearInstances();
			}
			for (int32 i = 0; bMarket && i < StallsInARow * 2; ++i)
			{
				FVector Front;
				const FVector At = StallAt(i / StallsInARow, i % StallsInARow, Front);
				if (CityCalendar::Chance(Day.Index, i, 30) < (Day.Weekday == 5 ? 0.97f : 0.8f)) // not everyone comes every day
				{
					// always the same trade in the same place: mostly fruit and clothes
					const float Trade = CityCalendar::Chance(7, i, 31);
					Stalls[Trade < 0.4f ? 0 : Trade < 0.64f ? 1 : Trade < 0.76f ? 2 : Trade < 0.88f ? 3 : 4]->AddInstance(FTransform(Front.Rotation(), At), true);
				}
			}
		}
		const bool bLights = (Day.Month == 12 && Day.Date >= 1) || (Day.Month == 1 && Day.Date <= 6);
		if (bLights != bLightsUp)
		{
			bLightsUp = bLights;
			if (bLights && Lights->GetInstanceCount() == 0)
			{
				HangLights();
			}
			Lights->SetVisibility(bLights);
		}
		EHappening Want = EHappening::None;
		const TPair<EHappening, FVector2D> All[] = {{EHappening::Market, (MarketFrom + MarketTo) * 0.5}, {EHappening::Football, Lawn}, {EHappening::Supporters, Gate}};
		for (const TPair<EHappening, FVector2D>& One : All)
		{
			if (FVector::Dist2D(Place(One.Value, 0.0), Eye) < Near && IsOn(One.Key))
			{
				Want = One.Key;
			}
		}
		const int32 Taken = Want == EHappening::None ? 0 : Want == EHappening::Football ? Players : NumPeople;
		const int32 Many = FMath::Min(WantRunners(Eye), NumPeople - Taken);
		if (Want != Now || SeenDay != Day.Index || Many != Runners)
		{
			Runners = Many;
			SeenDay = Day.Index;
			SetUp(Want);
		}
	}
	Run(DeltaSeconds);
	if (Now == EHappening::Football)
	{
		const double T = Clock + 1000.0 * CityCalendar::Chance(Day.Index, 0, 26);
		const FVector At = BallAt(T);
		Ball->AddWorldRotation(FRotator(0.f, 0.f, 200.f * DeltaSeconds));
		Ball->SetWorldLocation(At);
		for (int32 i = 0; i < Players; ++i)
		{
			const FVector P = PlayerAt(i, T);
			const FVector Go = P - Was[i];
			const bool bRuns = !Was[i].IsZero() && Go.Size2D() > 120.0 * DeltaSeconds;
			Move(i, P, float((bRuns ? Go : At - P).Rotation().Yaw), DeltaSeconds);
		}
	}
	else if (Now == EHappening::Market)
	{
		for (int32 i = 0; i < NumPeople; ++i)
		{
			FVector Front;
			if (i < NumPeople / 2)
			{
				// who sells: behind every other stall, near the middle of the row the player is in
				const int32 K = (i * 5 + 1) % (StallsInARow * 2);
				const FVector At = StallAt(K / StallsInARow, K % StallsInARow, Front) - Front * 60.0;
				Move(i, At + FVector(0.0, 0.0, Half), float(Front.Rotation().Yaw), DeltaSeconds);
				const float Beat = Clock * (1.1f + 0.1f * (i % 4)) + i;
				People[i].Reach(FWalkingBody::RightArm, 34.f + 8.f * FMath::Sin(Beat), 26.f + 9.f * FMath::Cos(Beat * 0.7f));
				People[i].Reach(FWalkingBody::LeftArm, 30.f, 32.f + 6.f * FMath::Sin(Beat * 0.6f));
			}
			else
			{
				// who buys: at a stall for some 20 seconds, then on to another one
				const double Turn = Clock / 24.0 + CityCalendar::Chance(Day.Index, i, 32);
				const int32 N = int32(Turn);
				auto Stop = [&](int32 Which)
				{
					const int32 K = int32(CityCalendar::Chance(Day.Index, Which * 32 + i, 33) * StallsInARow * 2) % (StallsInARow * 2);
					FVector F;
					const FVector S = StallAt(K / StallsInARow, K % StallsInARow, F);
					Front = F;
					return S + F * 150.0 + FVector(-F.Y, F.X, 0.0) * (150.0 * (CityCalendar::Chance(i, Which, 34) - 0.5));
				};
				const FVector To = Stop(N + 1), From = Stop(N);
				const FVector Look = -Front;
				const double Long = FVector::Dist(From, To), Going = FMath::Clamp(Long / 115.0 / 24.0, 0.05, 0.9); // share of the time spent walking
				const double Part = FMath::Clamp((Turn - N - (1.0 - Going)) / Going, 0.0, 1.0);
				const FVector P = FMath::Lerp(From, To, Part) + FVector(0.0, 0.0, Half);
				Move(i, P, float((Part > 0.0 && Part < 1.0 ? To - From : Look).Rotation().Yaw), DeltaSeconds);
			}
		}
	}
	else if (Now == EHappening::Supporters)
	{
		for (int32 i = 0; i < NumPeople; ++i)
		{
			// small groups that chat, sing and raise their arms
			const int32 Group = i / 4;
			const FVector2D Middle = Gate + FVector2D(CityCalendar::Chance(Day.Index, Group, 35) - 0.5, CityCalendar::Chance(Day.Index, Group, 36) - 0.5) * 16.0;
			const double Angle = PI * 0.5 * (i % 4) + CityCalendar::Chance(Day.Index, i, 37);
			const FVector2D At = Middle + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 0.85;
			Move(i, Place(At, 6.0 + Half), float(FMath::RadiansToDegrees(Angle)) + 180.f, DeltaSeconds);
			const float Song = FMath::Max(0.f, FMath::Sin(Clock * 0.35f + Group * 1.7f));
			if (Song > 0.35f)
			{
				const float Beat = FMath::Sin(Clock * 6.f + 0.3f * i);
				People[i].Hold(FWalkingBody::RightArm, FRotator(150.f + 14.f * Beat, 0.f, 0.f), 20.f);
				People[i].Hold(FWalkingBody::LeftArm, FRotator(150.f - 14.f * Beat, 0.f, 0.f), 20.f);
			}
		}
	}
}
