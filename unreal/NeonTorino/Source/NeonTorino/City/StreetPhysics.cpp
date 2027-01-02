#include "StreetPhysics.h"

#include "ChaosWheeledVehicleMovementComponent.h"
#include "CityWeather.h"
#include "CollisionShape.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "NeonTorinoPawn.h"
#include "Components/SphereComponent.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "PhysicsEngine/BodySetup.h"
#include "Player/CarSpecs.h"
#include "Transit/CarModels.h"

AStreetPhysics::AStreetPhysics()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Marks = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Marks"));
	Marks->SetupAttachment(Root);
	Marks->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Marks->SetCastShadow(false);
	Marks->SetCullDistances(12000, 15000);
}

const AStreetPhysics::FThing* AStreetPhysics::Find(const UStaticMesh* Mesh)
{
	static const FThing Things[] = {
		{TEXT("SM_Car_"), 1150.f, 150.f},
		{TEXT("SM_Bin_"), 25.f, 120.f},
		{TEXT("SM_Bench_"), 70.f, 300.f},
		{TEXT("SM_Barrier_"), 45.f, 250.f},
		{TEXT("SM_Dumpster"), 350.f, 200.f},
		{TEXT("SM_Lamp_"), 140.f, 700.f},
	};
	const FString Name = Mesh ? Mesh->GetName() : FString();
	for (const FThing& Thing : Things)
	{
		if (Name.StartsWith(Thing.Name))
		{
			// only what has a simple shape can fall
			const UBodySetup* Setup = Mesh->GetBodySetup();
			return Setup && Setup->AggGeom.GetElementCount() > 0 ? &Thing : nullptr;
		}
	}
	return nullptr;
}

void AStreetPhysics::Free(UInstancedStaticMeshComponent* From, int32 Index, const FThing& Thing)
{
	FTransform Place;
	if (!From->GetInstanceTransform(Index, Place, true))
	{
		return;
	}
	UStaticMeshComponent* Body = NewObject<UStaticMeshComponent>(this);
	Body->SetupAttachment(Root);
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetStaticMesh(From->GetStaticMesh());
	for (int32 k = 0; k < From->GetNumMaterials(); ++k)
	{
		Body->SetMaterial(k, From->GetMaterial(k));
	}
	if (!From->RemoveInstance(Index))
	{
		return;
	}
	Place.AddToTranslation(FVector(0, 0, 3.f)); // off the ground, or it would jump out of it
	Body->SetWorldTransform(Place);
	Body->SetCollisionProfileName(TEXT("PhysicsActor"));
	Body->RegisterComponent();
	Body->SetMassOverrideInKg(NAME_None, Thing.Mass);
	Body->SetLinearDamping(0.15f);
	Body->SetAngularDamping(0.4f);
	if (FCString::Strcmp(Thing.Name, TEXT("SM_Car_")) == 0)
	{
		// the model's shape has no wheels: without these it would lie on its floor, sunk in the road
		if (!Slippery)
		{
			Slippery = NewObject<UPhysicalMaterial>(this);
			Slippery->Friction = 0.35f;
			Slippery->StaticFriction = 0.35f;
			Slippery->Restitution = 0.05f;
		}
		Body->SetPhysMaterialOverride(Slippery);
		const int32 Model = CarModels::ByName(From->GetStaticMesh()->GetName());
		const FCarModel& Car = CarModels::Get(Model);
		for (int32 k = 0; k < 4; ++k)
		{
			USphereComponent* Wheel = NewObject<USphereComponent>(this);
			Wheel->InitSphereRadius(Car.WheelRadius);
			Wheel->SetupAttachment(Body);
			Wheel->SetRelativeLocation(FVector(k < 2 ? Car.FrontAxle : Car.RearAxle, (k % 2 ? 1.f : -1.f) * (Car.HalfTrack - 12.f), Car.WheelRadius));
			Wheel->SetCollisionProfileName(TEXT("PhysicsActor"));
			Wheel->SetPhysMaterialOverride(Slippery);
			Wheel->RegisterComponent();
			Wheel->WeldTo(Body);
		}
		Body->SetMassOverrideInKg(NAME_None, UCarSpecs::Of(Model).Mass > 0.f ? UCarSpecs::Of(Model).Mass : Thing.Mass);
	}
	Body->SetSimulatePhysics(true);
	Bodies.Add(Body);
	SinceBlow = 0.f;
	if (FCString::Strncmp(Thing.Name, TEXT("SM_Lamp_"), 8) == 0)
	{
		if (ACityWeather* const Weather = FindSystem<ACityWeather>(GetWorld()))
		{
			Weather->PutOutLamp(Place.GetLocation());
		}
	}
}

void AStreetPhysics::DrawMarks(const ANeonTorinoPawn* Car)
{
	constexpr int32 MaxMarks = 1500;
	constexpr float Piece = 45.f, Width = 19.f; // cm
	if (!Marks->GetStaticMesh())
	{
		UMaterialInterface* Black = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CitySkid.M_CitySkid"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
		if (!Black || !Plane)
		{
			return; // import_art.py has not made it yet
		}
		Marks->SetStaticMesh(Plane);
		Marks->SetMaterial(0, Black);
	}
	const UChaosWheeledVehicleMovementComponent* Move = Car->GetChaosVehicleMovement();
	const FVector Velocity = Car->GetVelocity();
	const double Across = FMath::Abs(FVector::DotProduct(Velocity, Car->GetActorRightVector()));
	ACityWeather* const Weather = FindSystem<ACityWeather>(GetWorld());
	const bool bWet = Weather && Weather->GetWet() > 0.4f;
	for (int32 k = 0; k < FMath::Min(4, Move->GetNumWheels()); ++k)
	{
		const FWheelStatus& Wheel = Move->GetWheelState(k);
		const bool bLocked = k >= 2 && const_cast<UChaosWheeledVehicleMovementComponent*>(Move)->GetHandbrakeInput();
		if (bWet || !Wheel.bInContact || Velocity.Size() < 350.0 || !(Across > 220.0 || bLocked || Wheel.bIsSkidding))
		{
			bMarking[k] = false;
			continue;
		}
		const FVector At = Wheel.ContactPoint + FVector(0, 0, 1.2f);
		if (!bMarking[k])
		{
			bMarking[k] = true;
			LastMark[k] = At;
			continue;
		}
		const FVector Way = At - LastMark[k];
		const float Length = float(Way.Size());
		if (Length < Piece)
		{
			continue;
		}
		if (Length < Piece * 6.f)
		{
			const FTransform Place(Way.Rotation(), LastMark[k] + Way * 0.5f, FVector((Length + 4.f) / 100.f, Width / 100.f, 1.f));
			if (Marks->GetInstanceCount() < MaxMarks)
			{
				Marks->AddInstance(Place, true);
			}
			else
			{
				Marks->UpdateInstanceTransform(NextMark, Place, true, true, true);
				NextMark = (NextMark + 1) % MaxMarks;
			}
		}
		LastMark[k] = At;
	}
}

void AStreetPhysics::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const ANeonTorinoPawn* Car = Player ? Cast<ANeonTorinoPawn>(Player->GetPawn()) : nullptr;
	if (!Car)
	{
		return;
	}
	DrawMarks(Car);
	// nobody flies: what lies under the car lifts it only a little
	SinceBlow += Dt;
	if (const FVector Now = Car->GetMesh()->GetPhysicsLinearVelocity(); SinceBlow < 1.5f && Now.Z > 130.0)
	{
		Car->GetMesh()->SetPhysicsLinearVelocity(FVector(Now.X, Now.Y, 130.0));
	}
	const FVector Velocity = Car->GetVelocity();
	const float Speed = float(Velocity.Size());
	if (Speed < 100.f)
	{
		return;
	}
	// the space the car is about to fill
	const FVector Step = Velocity * FMath::Max(0.05f, Dt * 2.f);
	const FVector Half(235.f + FMath::Abs(FVector::DotProduct(Step, Car->GetActorForwardVector())) * 0.5f,
		98.f + FMath::Abs(FVector::DotProduct(Step, Car->GetActorRightVector())) * 0.5f, 60.f);
	const FVector Centre = Car->GetActorLocation() + Step * 0.5f + FVector(0, 0, 75.f);
	TArray<FOverlapResult> Near;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(StreetPhysics), false, Car);
	GetWorld()->OverlapMultiByObjectType(Near, Centre, Car->GetActorQuat(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeBox(Half), Params);
	// the last copies first: taking one away renumbers those after it
	TArray<TPair<UInstancedStaticMeshComponent*, int32>> Copies;
	for (const FOverlapResult& Hit : Near)
	{
		UInstancedStaticMeshComponent* Instances = Cast<UInstancedStaticMeshComponent>(Hit.GetComponent());
		if (Instances && Hit.ItemIndex >= 0)
		{
			Copies.AddUnique(TPair<UInstancedStaticMeshComponent*, int32>(Instances, Hit.ItemIndex));
		}
	}
	Copies.Sort([](const auto& A, const auto& B) { return A.Value > B.Value; });
	for (const auto& Copy : Copies)
	{
		const FThing* Thing = Find(Copy.Key->GetStaticMesh());
		if (Thing && Speed > Thing->Speed)
		{
			Free(Copy.Key, Copy.Value, *Thing);
		}
	}
	for (int32 i = 0; Bodies.Num() > MaxBodies && i < Bodies.Num();)
	{
		if (!Bodies[i] || !Bodies[i]->WasRecentlyRendered(0.5f))
		{
			if (Bodies[i])
			{
				TArray<USceneComponent*> Parts;
				Bodies[i]->GetChildrenComponents(true, Parts);
				for (USceneComponent* Part : Parts)
				{
					Part->DestroyComponent();
				}
				Bodies[i]->DestroyComponent();
			}
			Bodies.RemoveAt(i);
		}
		else
		{
			++i;
		}
	}
}
