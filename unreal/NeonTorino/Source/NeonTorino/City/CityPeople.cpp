#include "CityPeople.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityPeople, Log, All);

namespace
{
	// art/ASSETS.md, A6: names and heights; hips and shoulders for someone 1.75 m tall
	const TCHAR* const PersonNames[] = {TEXT("SM_Person_A"), TEXT("SM_Person_B"), TEXT("SM_Person_C"), TEXT("SM_Person_D")};
	constexpr float PersonHeights[] = {178.f, 168.f, 172.f, 166.f};
	constexpr int32 NumLooks = UE_ARRAY_COUNT(PersonNames);
	constexpr float HipSide = 9.5f, HipUp = 90.f, ShoulderSide = 19.8f, ShoulderUp = 140.f;
	constexpr float CapsuleRadius = 28.f, CapsuleHalfHeight = 86.f;
	constexpr float StepCycle = 145.f; // cm walked in two steps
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
	if (!FindArt() || !ReadStreets())
	{
		SetActorTickEnabled(false);
		return;
	}
	People.SetNum(NumPeople);
	int32 Placed = 0;
	for (int32 i = 0; i < People.Num(); ++i)
	{
		People[i].Look = Random.RandRange(0, NumLooks - 1);
		People[i].Speed = Random.FRandRange(105.f, 155.f) * (People[i].Look == NumLooks - 1 ? 0.7f : 1.f);
		MakePerson(People[i]);
		Placed += Spawn(i, true);
	}
	UE_LOG(LogCityPeople, Log, TEXT("People: %d on %d sides of streets"), Placed, Paths.Num() / 2);
}

bool ACityPeople::FindArt()
{
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	FARFilter Filter;
	Filter.PackagePaths.Add(TEXT("/Game/Art"));
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(UStaticMesh::StaticClass()->GetClassPathName());
	Registry.ScanPathsSynchronous({TEXT("/Game/Art")});
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);
	auto Find = [&Assets](const FString& Name) -> UStaticMesh*
	{
		const FAssetData* Asset = Assets.FindByPredicate([&Name](const FAssetData& A) { return A.AssetName == FName(*Name); });
		return Asset ? Cast<UStaticMesh>(Asset->GetSoftObjectPath().TryLoad()) : nullptr;
	};
	for (const TCHAR* Name : PersonNames)
	{
		Trunks.Add(Find(Name));
		Legs.Add(Find(FString(Name) + TEXT("_Leg")));
		Arms.Add(Find(FString(Name) + TEXT("_Arm")));
		if (!Trunks[Trunks.Num() - 1] || !Legs[Legs.Num() - 1] || !Arms[Arms.Num() - 1])
		{
			UE_LOG(LogCityPeople, Log, TEXT("People: %s not imported yet, nobody on the streets"), Name);
			return false;
		}
	}
	return true;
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

void ACityPeople::MakePerson(FCityPerson& Person)
{
	const float K = PersonHeights[Person.Look] / 175.f;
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
	auto Part = [&](UStaticMesh* Mesh, const FVector& At, bool bMirror)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Person.Capsule);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRelativeLocation(At - FVector(0.f, 0.f, CapsuleHalfHeight)); // the capsule's origin is its middle
		C->SetRelativeScale3D(FVector(1.f, bMirror ? -1.f : 1.f, 1.f));
		C->RegisterComponent();
		return C;
	};
	Person.Trunk = Part(Trunks[Person.Look], FVector::ZeroVector, false);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		const FVector At(0.f, (bLeg ? HipSide : ShoulderSide) * (bLeft ? -K : K), (bLeg ? HipUp : ShoulderUp) * K);
		// the models are the left ones as seen in Blender (+X): mirrored on the right
		Person.Limbs.Add(Part(bLeg ? Legs[Person.Look] : Arms[Person.Look], At, !bLeft));
	}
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
		Person.Yaw = FMath::RadiansToDegrees(FMath::Atan2(float(Path.Dir.Y), float(Path.Dir.X)));
		// the sidewalk may be a few centimetres higher than the ground
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(P.X, P.Y, 200.f), FVector(P.X, P.Y, -300.f), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			GroundZ = FMath::Clamp(float(Hit.ImpactPoint.Z), 0.f, 30.f);
		}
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
	const float Phase = Person.Walked / StepCycle * 2.f * PI;
	const float Swing = FMath::Sin(Phase);
	const float Bob = 1.5f * FMath::Abs(FMath::Cos(Phase));
	Person.Capsule->SetWorldLocationAndRotation(FVector(Person.P.X, Person.P.Y, GroundZ + CapsuleHalfHeight + Bob), FRotator(0.f, Person.Yaw, 0.f),
		false, nullptr, ETeleportType::None);
	for (int32 i = 0; i < Person.Limbs.Num(); ++i)
	{
		// opposite leg and arm go forward together
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		const float Angle = Swing * (bLeg ? 24.f : 18.f) * (bLeft == bLeg ? 1.f : -1.f);
		Person.Limbs[i]->SetRelativeRotation(FRotator(Angle, 0.f, 0.f));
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
		float Step = Person.Speed * Dt;
		Person.Walked += Step;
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

void ACityPeople::OnPersonHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	// someone who is bumped into slowly stays on their feet
	if (!OtherActor || OtherActor == this || OtherActor->GetVelocity().Size() < 250.f)
	{
		return;
	}
	for (FCityPerson& Person : People)
	{
		if (Person.Capsule == HitComponent && Person.FallenAt < 0.f)
		{
			Person.FallenAt = float(GetWorld()->GetTimeSeconds());
			Person.Capsule->SetSimulatePhysics(true);
			Person.Capsule->SetMassOverrideInKg(NAME_None, 70.f);
			Person.Capsule->SetPhysicsLinearVelocity(OtherActor->GetVelocity() * 0.8f + FVector(0.f, 0.f, 150.f));
			return;
		}
	}
}
