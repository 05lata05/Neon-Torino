#include "CityPeople.h"

#include "CityWeather.h"
#include "Player/DeliverySystem.h"
#include "Kismet/GameplayStatics.h"
#include "Neighbours.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Player/OnFootPlayer.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Transit/CityTraffic.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityPeople, Log, All);

namespace
{
	constexpr float CapsuleRadius = 28.f, CapsuleHalfHeight = 86.f;
	constexpr float RunSpeed = 430.f, FearTime = 14.f; // cm/s, seconds
	UStaticMesh* Thing(const TCHAR* Name)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Life/SM_Life_%s.SM_Life_%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	const TCHAR* NeighboursSlot = TEXT("NeonTorinoNeighbours");
	constexpr float FallTime = 25.f;   // seconds someone stays on the ground
}

ACityPeople::ACityPeople()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void ACityPeople::BeginPlay()
{
	Super::BeginPlay();
	Random.Initialize(FMath::Rand());
	if (!ReadStreets())
	{
		SetActorTickEnabled(false);
		return;
	}
	People.SetNum(NumPeople);
	Wanted = NumPeople;
	int32 Placed = 0;
	for (int32 i = 0; i < People.Num(); ++i)
	{
		People[i].Look = Random.RandRange(0, FWalkingBody::NumLooks - 1);
		People[i].Speed = Random.FRandRange(105.f, 155.f) * (FWalkingBody::IsOld(People[i].Look) ? 0.7f : 1.f);
		if (!MakePerson(People[i]))
		{
			UE_LOG(LogCityPeople, Log, TEXT("People: the models are not imported yet, nobody on the streets"));
			People.Reset();
			SetActorTickEnabled(false);
			return;
		}
		Placed += Spawn(i, true);
	}
	// after them, the neighbours
	Friends = Cast<UNeonTorinoNeighbours>(UGameplayStatics::LoadGameFromSlot(NeighboursSlot, 0));
	if (!Friends)
	{
		Friends = NewObject<UNeonTorinoNeighbours>(this);
	}
	Friends->Days.SetNumZeroed(Neighbours::Num);
	while (Friends->LastDay.Num() < Neighbours::Num)
	{
		Friends->LastDay.Add(-1);
	}
	FSantaRitaData Data;
	Data.Load(GetWorld(), DataFile);
	for (int32 k = 0; k < Neighbours::Num; ++k)
	{
		const FNeighbour& One = Neighbours::Get(k);
		const FVector W = Data.ToWorld(One.East, One.South);
		int32 Home = INDEX_NONE;
		double Least = 1e12;
		for (int32 p = 0; p < Paths.Num(); ++p)
		{
			const double Away = FVector2D::Distance(Paths[p].A + Paths[p].Dir * (Paths[p].Length * 0.5f), FVector2D(W));
			if (Paths[p].Length > 4000.f && Away < Least)
			{
				Least = Away;
				Home = p;
			}
		}
		Homes.Add(Home);
		FCityPerson& Person = People.AddDefaulted_GetRef();
		Person.Neighbour = k;
		Person.Look = One.Look;
		MakePerson(Person);
		Hide(Person);
	}
	UE_LOG(LogCityPeople, Log, TEXT("People: %d on %d sides of streets"), Placed, Paths.Num() / 2);
}

bool ACityPeople::NearestSidewalk(const FVector2D& P, float Reach, FVector2D& Out) const
{
	double Least = Reach;
	for (const FPath& Path : Paths)
	{
		// not where it crosses the next street
		const double Room = FMath::Min(1400.0, Path.Length * 0.4);
		const FVector2D At = Path.A + Path.Dir * FMath::Clamp(FVector2D::DotProduct(P - Path.A, Path.Dir), Room, Path.Length - Room);
		const double D = FVector2D::Distance(P, At);
		if (D < Least)
		{
			Least = D;
			Out = At;
		}
	}
	return Least < Reach;
}

bool ACityPeople::ReadStreets()
{
	FSantaRitaData Data, Scatter;
	if (!Data.Load(GetWorld(), DataFile) || !Scatter.Load(GetWorld(), ScatterFile, Data.AxisMode))
	{
		return false;
	}
	TArray<FVector2D> Nodes;
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FSantaRitaData::ReadPoint(N, E, S);
		const FVector W = Data.ToWorld(E, S);
		Nodes.Add(FVector2D(W.X, W.Y));
	}
	Leaving.SetNum(Nodes.Num());
	auto AddPath = [&](int32 From, int32 To, float Offset, int32 Side)
	{
		FPath Path;
		Path.FromNode = From;
		Path.ToNode = To;
		Path.Length = float(FVector2D::Distance(Nodes[From], Nodes[To]));
		Path.Dir = (Nodes[To] - Nodes[From]) / FMath::Max(1.f, Path.Length);
		Path.Side = Side;
		Path.A = Nodes[From] + FVector2D(-Path.Dir.Y, Path.Dir.X) * (Offset * Side); // Unreal: X forward, Y right
		Leaving[From].Add(Paths.Num());
		return Paths.Add(Path);
	};
	for (const TSharedPtr<FJsonValue>& V : Scatter.Array(TEXT("walks")))
	{
		const TArray<TSharedPtr<FJsonValue>>& W = V->AsArray();
		if (W.Num() < 4)
		{
			continue;
		}
		const int32 A = int32(W[0]->AsNumber()), B = int32(W[1]->AsNumber());
		if (A == B || !Nodes.IsValidIndex(A) || !Nodes.IsValidIndex(B))
		{
			continue;
		}
		for (int32 Side : {1, -1})
		{
			const float Offset = float(W[Side > 0 ? 2 : 3]->AsNumber()) * 100.f;
			if (Offset > 0.f)
			{
				const int32 There = AddPath(A, B, Offset, Side);
				const int32 Back = AddPath(B, A, Offset, -Side);
				Paths[There].Back = Back;
				Paths[Back].Back = There;
			}
		}
	}
	return !Paths.IsEmpty();
}

bool ACityPeople::MakePerson(FCityPerson& Person)
{
	Person.Capsule = NewObject<UCapsuleComponent>(this);
	Person.Capsule->SetupAttachment(Root);
	Person.Capsule->SetUsingAbsoluteLocation(true);
	Person.Capsule->SetUsingAbsoluteRotation(true);
	Person.Capsule->SetMobility(EComponentMobility::Movable);
	Person.Capsule->InitCapsuleSize(CapsuleRadius, CapsuleHalfHeight);
	Person.Capsule->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Person.Capsule->SetCollisionObjectType(ECC_Pawn); // the traffic and the trams stop for people
	Person.Capsule->SetNotifyRigidBodyCollision(true);
	Person.Capsule->OnComponentHit.AddDynamic(this, &ACityPeople::OnPersonHit);
	Person.Capsule->RegisterComponent();
	return Person.Body.Build(this, Person.Capsule, Person.Look, -CapsuleHalfHeight, Person.Neighbour != INDEX_NONE ? Neighbours::Get(Person.Neighbour).Clothes : Random.RandRange(0, 7));
}

int32 ACityPeople::NextPath(int32 Index) const
{
	// round the corner without crossing: with the road on the left, the sharpest turn to the right, and the other way
	const FPath& Path = Paths[Index];
	int32 Best = INDEX_NONE;
	float BestTurn = -1e9f;
	for (int32 Out : Leaving[Path.ToNode])
	{
		const FPath& Option = Paths[Out];
		if (Option.Side != Path.Side || Option.ToNode == Path.FromNode)
		{
			continue;
		}
		const float Turn = FMath::RadiansToDegrees(FMath::Atan2(
			float(Path.Dir.X * Option.Dir.Y - Path.Dir.Y * Option.Dir.X), float(FVector2D::DotProduct(Path.Dir, Option.Dir)))) * Path.Side;
		if (Turn > BestTurn)
		{
			BestTurn = Turn;
			Best = Out;
		}
	}
	return Best != INDEX_NONE ? Best : Path.Back;
}

FVector2D ACityPeople::CornerOf(int32 Index, int32 NextIndex) const
{
	const FPath& Path = Paths[Index];
	const FPath& Next = Paths[NextIndex];
	const FVector2D End = Path.A + Path.Dir * Path.Length;
	if (NextIndex == Path.Back)
	{
		return End - Path.Dir * FMath::Min(300.f, Path.Length * 0.3f); // turns back a little before the end
	}
	const double Det = Path.Dir.X * Next.Dir.Y - Path.Dir.Y * Next.Dir.X;
	if (FMath::Abs(Det) > 0.25)
	{
		const FVector2D AB = Next.A - Path.A;
		const double T = (AB.X * Next.Dir.Y - AB.Y * Next.Dir.X) / Det;
		if (T > Path.Length * 0.1 && T < Path.Length + 1500.0)
		{
			return Path.A + Path.Dir * T;
		}
	}
	return (End + Next.A) / 2;
}

bool ACityPeople::Spawn(int32 Index, bool bAnywhere)
{
	FCityPerson& Person = People[Index];
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	FVector Eye = FVector::ZeroVector;
	FRotator View = FRotator::ZeroRotator;
	if (Controller)
	{
		Controller->GetPlayerViewPoint(Eye, View);
	}
	const FVector2D Player(Eye.X, Eye.Y), Look(View.Vector().X, View.Vector().Y);
	Person.Capsule->SetSimulatePhysics(false);
	if (Index >= Wanted)
	{
		Person.Path = INDEX_NONE;
		Person.Capsule->SetVisibility(false, true);
		Person.Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return false;
	}
	for (int32 Try = 0; Try < 200; ++Try)
	{
		const int32 i = Random.RandRange(0, Paths.Num() - 1);
		const FPath& Path = Paths[i];
		const float S = Random.FRandRange(0.15f, 0.85f) * Path.Length;
		const FVector2D P = Path.A + Path.Dir * S;
		const double D = FVector2D::Distance(P, Player);
		if (D > DespawnDistance * 0.9 || D < (bAnywhere ? 1000.0 : SpawnDistance) ||
			(!bAnywhere && D < DespawnDistance * 0.6 && FVector2D::DotProduct((P - Player).GetSafeNormal(), Look) > 0.3))
		{
			continue;
		}
		Place(Person, i, S);
		return true;
	}
	Hide(Person);
	return false;
}

void ACityPeople::Hide(FCityPerson& Person)
{
	Person.Path = INDEX_NONE;
	Person.Capsule->SetVisibility(false, true);
	Person.Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void ACityPeople::Place(FCityPerson& Person, int32 PathIndex, float S)
{
	const FPath& Path = Paths[PathIndex];
	Person.Path = PathIndex;
	Person.Next = NextPath(PathIndex);
	Person.P = Person.From = Path.A + Path.Dir * S;
	Person.To = CornerOf(PathIndex, Person.Next);
	Person.S = 0.f;
	Person.FallenAt = -1.f;
	Person.Strength = 100.f;
	Person.Fear = 0.f;
	Person.Yaw = FMath::RadiansToDegrees(FMath::Atan2(float(Path.Dir.Y), float(Path.Dir.X)));
	Person.Capsule->SetSimulatePhysics(false);
	Person.Capsule->SetVisibility(true, true);
	Equip(Person);
	Person.Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Pose(Person);
}

bool ACityPeople::Arrive(FCityPerson& Person)
{
	EErrand Errand;
	const int32 Home = Homes.IsValidIndex(Person.Neighbour) ? Homes[Person.Neighbour] : INDEX_NONE;
	const APawn* Pawn = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
	if (Home == INDEX_NONE || !Weather || !Pawn || !Neighbours::IsAbout(Person.Neighbour, Weather->GetDay(), Weather->GetHour(), Weather->GetRainAmount(), Errand))
	{
		return false;
	}
	// out of their own door: not under the nose of the player
	const float S = Paths[Home].Length * (0.2f + 0.6f * CityCalendar::Chance(Weather->GetDay().Index, Person.Neighbour, 92));
	const double Away = FVector2D::Distance(Paths[Home].A + Paths[Home].Dir * S, FVector2D(Pawn->GetActorLocation()));
	if (Away > DespawnDistance * 0.9 || Away < 1800.0)
	{
		return false;
	}
	Place(Person, Home, S);
	return true;
}

bool ACityPeople::Known(FCityPerson& Person)
{
	const int32 Who = Person.Neighbour, Today = Weather->GetDay().Index;
	if (Who == INDEX_NONE || !Friends || Person.Fear > 0.f || Person.Strength < 100.f || Person.Spoken > 1)
	{
		return false;
	}
	if (Person.Spoken == 1)
	{
		Said = Neighbours::Story(Who);
		return true;
	}
	if (Friends->LastDay[Who] == Today)
	{
		return false; // greeted already
	}
	Said = Neighbours::Greeting(Who, Friends->Days[Who]);
	if (Friends->Days[Who] >= 2)
	{
		const FNeighbour& One = Neighbours::Get(Who);
		if (TActorIterator<ADeliverySystem> Purse(GetWorld()); Purse && One.Euros > 0)
		{
			Purse->Earn(One.Euros);
		}
		const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
		if (AOnFootPlayer* Player = Controller ? Cast<AOnFootPlayer>(Controller->GetPawn()) : nullptr)
		{
			Player->Heal(One.Health);
		}
	}
	++Friends->Days[Who];
	Friends->LastDay[Who] = Today;
	UGameplayStatics::SaveGameToSlot(Friends, NeighboursSlot, 0);
	return true;
}

FVector ACityPeople::FindNeighbour(int32 Index, FString& Name, int32& Days, FVector& Forward) const
{
	Name = Neighbours::Get(Index).Name;
	Days = Friends && Friends->Days.IsValidIndex(Index) ? Friends->Days[Index] : 0;
	for (const FCityPerson& Person : People)
	{
		if (Person.Neighbour == Index && Person.Path != INDEX_NONE)
		{
			Forward = Person.Capsule->GetForwardVector();
			return Person.Capsule->GetComponentLocation();
		}
	}
	return FVector::ZeroVector;
}

void ACityPeople::Equip(FCityPerson& Person)
{
	// a new errand each time they come into the scene, from the hour and the weather
	const float Rain = Weather ? Weather->GetRainAmount() : 0.f, Hour = Weather ? Weather->GetHour() : 12.f;
	const FCityDay Day = Weather ? Weather->GetDay() : CityCalendar::Get(CityCalendar::FirstDay);
	Person.Errand = CityCalendar::Errand(Day, Hour, Rain, Random.FRand());
	Person.Character = ECharacter(Random.RandRange(0, int32(ECharacter::Num) - 1));
	Person.Spoken = 0;
	Person.StandsUntil = -1.f;
	if (Person.Neighbour != INDEX_NONE)
	{
		Neighbours::IsAbout(Person.Neighbour, Day, Hour, Rain, Person.Errand);
		Person.Character = Neighbours::Get(Person.Neighbour).Character;
	}
	const bool bOld = FWalkingBody::IsOld(Person.Look);
	if (bOld && (Person.Errand == EErrand::Run || Person.Errand == EErrand::School || Person.Errand == EErrand::Bike))
	{
		Person.Errand = EErrand::Shop;
	}
	const float Pace = Random.FRandRange(105.f, 150.f) * (bOld ? 0.7f : 1.f);
	Person.Speed = Person.Errand == EErrand::Run ? Random.FRandRange(250.f, 330.f) : Person.Errand == EErrand::Bike ? Random.FRandRange(300.f, 380.f)
		: Person.Errand == EErrand::Work															   ? Pace * 1.2f
		: Person.Errand == EErrand::Pram || Person.Errand == EErrand::Dog							   ? Pace * 0.85f
																									   : Pace;
	Person.bWet = false;
	while (Person.Things.Num() < 5)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Person.Capsule);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		Person.Things.Add(C);
	}
	if (!Person.Umbrella)
	{
		Person.Umbrella = NewObject<UStaticMeshComponent>(this);
		Person.Umbrella->SetupAttachment(Person.Capsule);
		Person.Umbrella->SetMobility(EComponentMobility::Movable);
		Person.Umbrella->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Person.Umbrella->SetStaticMesh(Thing(TEXT("Umbrella")));
		Person.Umbrella->RegisterComponent();
	}
	auto Give = [&Person](int32 Index, const TCHAR* Name, USceneComponent* To, const FVector& At)
	{
		UStaticMeshComponent* C = Person.Things[Index];
		C->SetStaticMesh(Thing(Name));
		C->AttachToComponent(To, FAttachmentTransformRules::KeepRelativeTransform);
		C->SetRelativeLocationAndRotation(At, FRotator::ZeroRotator);
	};
	for (UStaticMeshComponent* C : Person.Things)
	{
		C->SetStaticMesh(nullptr);
		C->SetRelativeScale3D(FVector::OneVector);
	}
	const FVector Hand(0.f, 0.f, -FWalkingBody::HandAt);
	const float Floor = -CapsuleHalfHeight;
	switch (Person.Errand)
	{
	case EErrand::Work:
		Give(0, TEXT("Briefcase"), Person.Body.Lower[FWalkingBody::LeftArm], Hand);
		break;
	case EErrand::School:
		Give(0, TEXT("Backpack"), Person.Body.Trunk, FVector(0.f, 0.f, Person.Body.Shoulder(true).Z - Floor));
		break;
	case EErrand::Shop:
		Give(0, TEXT("Shopping"), Person.Body.Lower[FWalkingBody::LeftArm], Hand);
		if (Random.FRand() < 0.4f && Rain < 0.1f)
		{
			Give(1, TEXT("Shopping"), Person.Body.Lower[FWalkingBody::RightArm], Hand);
		}
		break;
	case EErrand::Phone:
		Give(0, TEXT("Phone"), Person.Body.Lower[FWalkingBody::LeftArm], Hand);
		Person.Things[0]->SetRelativeRotation(FRotator(-60.f, 180.f, 0.f));
		break;
	case EErrand::Dog:
		Give(0, TEXT("Dog"), Person.Capsule, FVector(95.f, -42.f, Floor));
		for (int32 i = 0; i < 4; ++i)
		{
			Give(1 + i, TEXT("Dog_Leg"), Person.Things[0], FVector(i < 2 ? 20.f : -19.f, i % 2 ? 7.f : -7.f, 30.f));
		}
		break;
	case EErrand::Pram:
		Give(0, TEXT("Pram"), Person.Capsule, FVector(87.f, 0.f, Floor));
		break;
	case EErrand::Bike:
		Give(0, TEXT("Bicycle"), Person.Capsule, FVector(20.f, 0.f, Floor));
		Give(1, TEXT("Wheel"), Person.Things[0], FVector(53.f, 0.f, 34.f));
		Give(2, TEXT("Wheel"), Person.Things[0], FVector(-50.f, 0.f, 34.f));
		break;
	default:
		break;
	}
}

void ACityPeople::Handle(FCityPerson& Person)
{
	FWalkingBody& Body = Person.Body;
	if (Person.Fear > 0.f && Person.Errand != EErrand::Bike)
	{
		return; // they run with the arms free
	}
	const float Phase = Person.Walked / 70.f * PI;
	switch (Person.Errand)
	{
	case EErrand::Work:
	case EErrand::Shop:
		Body.Hold(FWalkingBody::LeftArm, FRotator(4.f * FMath::Sin(Phase), 0.f, 3.f), 4.f); // the weight keeps the arm down
		break;
	case EErrand::Phone:
		Body.Reach(FWalkingBody::LeftArm, 26.f, 14.f);
		break;
	case EErrand::Dog:
		Body.Reach(FWalkingBody::LeftArm, 34.f, 34.f);
		for (int32 i = 0; i < 4; ++i)
		{
			const float Way = (i == 0 || i == 3) ? 1.f : -1.f;
			Person.Things[1 + i]->SetRelativeRotation(FRotator(26.f * Way * FMath::Sin(Person.Walked / 22.f), 0.f, 0.f));
		}
		break;
	case EErrand::Pram:
	{
		const float Below = Body.Shoulder(true).Z + CapsuleHalfHeight - 102.f;
		Body.Reach(FWalkingBody::LeftArm, 42.f, Below);
		Body.Reach(FWalkingBody::RightArm, 42.f, Below);
		break;
	}
	case EErrand::Bike:
		Body.Ride(94.f, -Person.Walked * 1.25f);
		Body.Reach(FWalkingBody::LeftArm, 42.f, 38.f);
		Body.Reach(FWalkingBody::RightArm, 42.f, 38.f);
		Person.Things[1]->SetRelativeRotation(FRotator(-FMath::Fmod(Person.Walked * 1.685f, 360.f), 0.f, 0.f));
		Person.Things[2]->SetRelativeRotation(FRotator(-FMath::Fmod(Person.Walked * 1.685f, 360.f), 0.f, 0.f));
		break;
	default:
		break;
	}
	if (Person.bWet)
	{
		Body.Reach(FWalkingBody::RightArm, 24.f, 14.f);
	}
}

void ACityPeople::Pose(FCityPerson& Person)
{
	Person.Capsule->SetWorldLocationAndRotation(FVector(Person.P.X, Person.P.Y, GroundZ + CapsuleHalfHeight), FRotator(0.f, Person.Yaw, 0.f),
		false, nullptr, ETeleportType::None);
	Person.Body.Swing(Person.Walked, Person.Fear > 0.f || Person.Errand == EErrand::Run ? 1.6f : 1.f);
	const bool bHands = Person.Errand != EErrand::Run && Person.Errand != EErrand::Bike && Person.Errand != EErrand::Pram;
	const bool bOpen = bHands && Person.Fear <= 0.f && Weather && Weather->GetRainAmount() > 0.3f && Person.Look % 8 != 5; // one in eight never has one
	if (Person.Umbrella && (bOpen != Person.bWet || Person.Umbrella->IsVisible() != bOpen))
	{
		Person.bWet = bOpen;
		Person.Umbrella->SetVisibility(bOpen);
		Person.Umbrella->SetRelativeLocation(Person.Body.Shoulder(false) + FVector(24.f, 0.f, -14.f));
	}
	if (Person.Things.Num())
	{
		Handle(Person);
	}
}

void ACityPeople::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	const float Now = float(GetWorld()->GetTimeSeconds());
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	const FVector At = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
	const FVector2D Player(At.X, At.Y);
	FVector2D Eye = Player, Look = FVector2D::ZeroVector;
	if (Controller && Controller->PlayerCameraManager)
	{
		Eye = FVector2D(Controller->PlayerCameraManager->GetCameraLocation());
		Look = FVector2D(Controller->PlayerCameraManager->GetCameraRotation().Vector());
	}
	if (!Weather)
	{
		if (TActorIterator<ACityWeather> It(GetWorld()); It)
		{
			Weather = *It;
		}
	}
	if ((NextCount -= Dt) <= 0.f && Weather)
	{
		NextCount = 1.f;
		Wanted = FMath::RoundToInt(NumPeople * FMath::Min(1.f, CityCalendar::Crowd(Weather->GetDay(), Weather->GetHour(), Weather->GetRainAmount())));
	}
	const FVector Ahead = Pawn ? Pawn->GetActorForwardVector() : FVector::ForwardVector;
	const bool bOnFoot = Pawn && Pawn->IsA(AOnFootPlayer::StaticClass());
	double Nearest = 260.0;
	Facing = INDEX_NONE;
	for (int32 i = 0; i < People.Num(); ++i)
	{
		FCityPerson& Person = People[i];
		if (Person.Neighbour != INDEX_NONE)
		{
			EErrand Errand;
			if (Person.Path == INDEX_NONE)
			{
				if (Random.FRand() < Dt)
				{
					Arrive(Person);
				}
				continue;
			}
			// too far, taken away, or their time is over and nobody looks closely
			const double Gone = FVector2D::Distance(Person.P, Player);
			if (Gone > DespawnDistance || (Person.FallenAt >= 0.f && Now - Person.FallenAt > FallTime && Gone > 3000.0) ||
				(Gone > 3000.0 && Weather && !Neighbours::IsAbout(Person.Neighbour, Weather->GetDay(), Weather->GetHour(), Weather->GetRainAmount(), Errand)))
			{
				Person.Capsule->SetSimulatePhysics(false);
				Hide(Person);
				continue;
			}
		}
		if (Person.Path == INDEX_NONE)
		{
			if (i < Wanted && Random.FRand() < Dt)
			{
				Spawn(i, false); // about once a second
			}
			continue;
		}
		const double Away = FVector2D::Distance(Person.P, Player);
		if (Person.FallenAt >= 0.f)
		{
			if (Person.Neighbour == INDEX_NONE && Now - Person.FallenAt > FallTime && Away > 3000.0)
			{
				Spawn(i, false);
			}
			continue;
		}
		if (Person.Neighbour == INDEX_NONE && (Away > DespawnDistance || (i >= Wanted && Away > SpawnDistance))) // too far, or gone home
		{
			Spawn(i, false);
			continue;
		}
		Person.Fear = FMath::Max(0.f, Person.Fear - Dt);
		if (bOnFoot && Away < Nearest && FVector2D::DotProduct((Person.P - Player).GetSafeNormal(), FVector2D(Ahead)) > 0.3)
		{
			Nearest = Away;
			Facing = i;
		}
		if (Now < Person.StandsUntil && Person.Fear <= 0.f)
		{
			// stopped to talk, looking at the player
			if (Away > 500.0)
			{
				Person.StandsUntil = -1.f;
			}
			const FVector2D To = Player - Person.P;
			const float Turn = FMath::FindDeltaAngleDegrees(Person.Yaw, FMath::RadiansToDegrees(FMath::Atan2(float(To.Y), float(To.X))));
			Person.Yaw += FMath::Clamp(Turn, -240.f * Dt, 240.f * Dt);
			Pose(Person);
			if (i == Speaker && Now < SaidUntil - 1.f && Person.Errand != EErrand::Pram && !Person.bWet)
			{
				const float Beat = Now * (Person.Character == ECharacter::Shy ? 1.5f : 3.2f); // the hand goes with the words
				Person.Body.Reach(FWalkingBody::RightArm, 28.f + 7.f * FMath::Sin(Beat), 30.f + 9.f * FMath::Cos(Beat * 0.7f));
			}
			continue;
		}
		const float Step = (Person.Fear > 0.f ? RunSpeed : Person.Speed) * Dt;
		Person.Walked += Step * (Person.Fear > 0.f ? 0.62f : Person.Errand == EErrand::Run ? 0.68f : 1.f); // longer steps when running
		Person.S += Step;
		const float Length = float(FVector2D::Distance(Person.From, Person.To));
		if (Person.S >= Length)
		{
			// the corner: on to the next side of a street
			Person.S = 0.f;
			Person.Path = Person.Next;
			Person.Next = NextPath(Person.Path);
			Person.From = Person.To;
			Person.To = CornerOf(Person.Path, Person.Next);
		}
		const FVector2D Dir = (Person.To - Person.From).GetSafeNormal();
		Person.P = Person.From + Dir * Person.S;
		if (Dir.SizeSquared() > 0.5)
		{
			// turn round smoothly, 240 degrees a second
			const float Delta = FMath::FindDeltaAngleDegrees(Person.Yaw, FMath::RadiansToDegrees(FMath::Atan2(float(Dir.Y), float(Dir.X))));
			Person.Yaw += FMath::Clamp(Delta, -240.f * Dt, 240.f * Dt);
		}
		// nine moving pieces each: far away or behind the camera they move once in a few frames
		const bool bBehind = Away > 1200.0 && FVector2D::DotProduct(Person.P - Eye, Look) < 0.0;
		const uint64 Every = bBehind ? 8 : Away > 6000.0 ? 3 : Away > 3000.0 ? 2 : 1;
		if ((GFrameCounter + i) % Every == 0)
		{
			Pose(Person);
		}
		// far away only the trunk casts a shadow
		if (const bool bClose = Away < (Person.bShadows ? 3500.0 : 3000.0); bClose != Person.bShadows)
		{
			Person.bShadows = bClose;
			for (int32 k = 0; k < Person.Body.Limbs.Num(); ++k)
			{
				Person.Body.Limbs[k]->SetCastShadow(bClose);
				Person.Body.Lower[k]->SetCastShadow(bClose);
			}
		}
	}
}

void ACityPeople::Fall(FCityPerson& Person, const FVector& Push)
{
	Person.FallenAt = float(GetWorld()->GetTimeSeconds());
	Person.Capsule->SetSimulatePhysics(true);
	Person.Capsule->SetMassOverrideInKg(NAME_None, 70.f);
	Person.Capsule->SetPhysicsLinearVelocity(Push);
}

void ACityPeople::TurnBack(FCityPerson& Person)
{
	Person.Path = Paths[Person.Path].Back;
	Person.Next = NextPath(Person.Path);
	Person.From = Person.P;
	Person.To = CornerOf(Person.Path, Person.Next);
	Person.S = 0.f;
}

bool ACityPeople::Strike(const UPrimitiveComponent* Which, const FVector& Push, float Damage)
{
	for (FCityPerson& Person : People)
	{
		if (Person.Capsule.Get() == Which && Person.Path != INDEX_NONE && Person.FallenAt < 0.f)
		{
			Person.Strength -= Damage;
			if (Person.Strength <= 0.f)
			{
				Fall(Person, Push);
			}
			return true;
		}
	}
	return false;
}

void ACityPeople::Scare(const FVector& At, float Radius)
{
	const FVector2D From(At);
	for (FCityPerson& Person : People)
	{
		if (Person.Path == INDEX_NONE || Person.FallenAt >= 0.f || FVector2D::Distance(Person.P, From) > Radius)
		{
			continue;
		}
		Person.Fear = FearTime;
		if (FVector2D::DotProduct(Person.To - Person.From, From - Person.P) > 0.0)
		{
			TurnBack(Person);
		}
	}
}

int32 ACityPeople::CountRunning() const
{
	int32 Count = 0;
	for (const FCityPerson& Person : People)
	{
		Count += Person.Path != INDEX_NONE && Person.FallenAt < 0.f && Person.Fear > 0.f;
	}
	return Count;
}

void ACityPeople::OnPersonHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	// someone who is bumped into slowly stays on their feet
	if (!OtherActor || OtherActor == this || OtherActor->GetVelocity().Size() < 250.f)
	{
		return;
	}
	for (FCityPerson& Person : People)
	{
		if (Person.Capsule.Get() == HitComponent && Person.FallenAt < 0.f)
		{
			if (const APawn* Driver = Cast<APawn>(OtherActor); Driver && Driver->IsPlayerControlled())
			{
				for (TActorIterator<ACityTraffic> It(GetWorld()); It; ++It)
				{
					It->AddHeat(2);
				}
			}
			Fall(Person, OtherActor->GetVelocity() * 0.8f + FVector(0.f, 0.f, 150.f));
			return;
		}
	}
}

int32 ACityPeople::CountErrand(int32 Errand) const
{
	int32 Count = 0;
	for (const FCityPerson& Person : People)
	{
		Count += Person.Path != INDEX_NONE && (Errand < 0 || int32(Person.Errand) == Errand);
	}
	return Count;
}

FVector ACityPeople::FindErrand(int32 Errand, FVector Near, FVector& Forward) const
{
	double Least = 1e12;
	FVector Found = FVector::ZeroVector;
	for (const FCityPerson& Person : People)
	{
		const double D = Person.Capsule ? FVector::Dist(Person.Capsule->GetComponentLocation(), Near) : 1e12;
		if (Person.Path != INDEX_NONE && Person.FallenAt < 0.f && (Errand < 0 || int32(Person.Errand) == Errand) && D < Least)
		{
			Least = D;
			Found = Person.Capsule->GetComponentLocation();
			Forward = Person.Capsule->GetForwardVector();
		}
	}
	return Found;
}

bool ACityPeople::Talk()
{
	if (!People.IsValidIndex(Facing) || !Weather)
	{
		return false;
	}
	FCityPerson& Person = People[Facing];
	const float Now = float(GetWorld()->GetTimeSeconds());
	Speaker = Facing;
	const bool bKnown = Known(Person);
	if (!bKnown)
	{
		Said = PeopleTalk::Answer(Person.Character, Person.Spoken, Weather->GetDay(), Weather->GetHour(), Weather->GetRainAmount(), Person.Errand, Person.Fear > 0.f || Person.Strength < 100.f, Speaker);
	}
	const bool bGoing = Said.bLast && Now < SaidUntil && Person.Spoken > 4; // already said goodbye: they do not stop again
	++Person.Spoken;
	SaidUntil = Now + 5.f;
	Person.StandsUntil = bGoing ? -1.f : Said.bLast ? Now + 1.2f : Now + 6.f; // on their way again if nobody answers
	return true;
}

FString ACityPeople::GetWords(bool bItalian) const
{
	if (Speaker != INDEX_NONE && GetWorld()->GetTimeSeconds() < SaidUntil)
	{
		const FString& Words = bItalian ? Said.Italian : Said.English;
		if (People.IsValidIndex(Speaker) && People[Speaker].Neighbour != INDEX_NONE)
		{
			return FString::Printf(TEXT("%s: \u00AB%s\u00BB%s"), Neighbours::Get(People[Speaker].Neighbour).Name, *Words, Said.bLast ? TEXT("") : TEXT("   G"));
		}
		return FString::Printf(TEXT("\u00AB%s\u00BB%s"), *Words, Said.bLast ? TEXT("") : TEXT("   G"));
	}
	if (Facing != INDEX_NONE && People[Facing].Neighbour != INDEX_NONE && People[Facing].Fear <= 0.f && Friends && Friends->Days[People[Facing].Neighbour] > 0)
	{
		const TCHAR* Name = Neighbours::Get(People[Facing].Neighbour).Name;
		return bItalian ? FString::Printf(TEXT("G: saluta %s"), Name) : FString::Printf(TEXT("G: greet %s"), Name);
	}
	return Facing != INDEX_NONE && People[Facing].Fear <= 0.f ? FString(bItalian ? TEXT("G: parla") : TEXT("G: talk")) : FString();
}
