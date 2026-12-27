#include "CityPeople.h"

#include "Components/CapsuleComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Transit/CityTraffic.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityPeople, Log, All);

namespace
{
	constexpr float CapsuleRadius = 28.f, CapsuleHalfHeight = 86.f;
	constexpr float RunSpeed = 430.f, FearTime = 14.f; // cm/s, seconds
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
	return Person.Body.Build(this, Person.Capsule, Person.Look, -CapsuleHalfHeight, Random.RandRange(0, 7));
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
		Person.Path = i;
		Person.Next = NextPath(i);
		Person.From = P;
		Person.To = CornerOf(i, Person.Next);
		Person.S = 0.f;
		Person.P = P;
		Person.FallenAt = -1.f;
		Person.Strength = 100.f;
		Person.Fear = 0.f;
		Person.Yaw = FMath::RadiansToDegrees(FMath::Atan2(float(Path.Dir.Y), float(Path.Dir.X)));
		Person.Capsule->SetVisibility(true, true);
		Person.Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Pose(Person);
		return true;
	}
	Person.Path = INDEX_NONE;
	Person.Capsule->SetVisibility(false, true);
	Person.Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	return false;
}

void ACityPeople::Pose(FCityPerson& Person)
{
	Person.Capsule->SetWorldLocationAndRotation(FVector(Person.P.X, Person.P.Y, GroundZ + CapsuleHalfHeight), FRotator(0.f, Person.Yaw, 0.f),
		false, nullptr, ETeleportType::None);
	Person.Body.Swing(Person.Walked, Person.Fear > 0.f ? 1.6f : 1.f);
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
	for (int32 i = 0; i < People.Num(); ++i)
	{
		FCityPerson& Person = People[i];
		if (Person.Path == INDEX_NONE)
		{
			if (Random.FRand() < Dt)
			{
				Spawn(i, false); // about once a second
			}
			continue;
		}
		const double Away = FVector2D::Distance(Person.P, Player);
		if (Person.FallenAt >= 0.f)
		{
			if (Now - Person.FallenAt > FallTime && Away > 3000.0)
			{
				Spawn(i, false);
			}
			continue;
		}
		if (Away > DespawnDistance)
		{
			Spawn(i, false);
			continue;
		}
		Person.Fear = FMath::Max(0.f, Person.Fear - Dt);
		const float Step = (Person.Fear > 0.f ? RunSpeed : Person.Speed) * Dt;
		Person.Walked += Step * (Person.Fear > 0.f ? 0.62f : 1.f); // longer steps when running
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
		Pose(Person);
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
