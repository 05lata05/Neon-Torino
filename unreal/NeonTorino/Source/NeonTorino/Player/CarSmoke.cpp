#include "CarSmoke.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

ACarSmoke::ACarSmoke()
{
	PrimaryActorTick.bCanEverTick = true;
	Pieces = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Pieces"));
	RootComponent = Pieces;
	Pieces->SetMobility(EComponentMobility::Movable);
	Pieces->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pieces->SetCastShadow(false);
	Pieces->NumCustomDataFloats = 2; // opacity, darkness
}

ACarSmoke* ACarSmoke::Get(UWorld* World)
{
	if (ACarSmoke* const It = FindSystem<ACarSmoke>(World))
	{
		return It;
	}
	ACarSmoke* Smoke = World->SpawnActor<ACarSmoke>();
	UMaterialInterface* Soft = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CitySmoke.M_CitySmoke"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Smoke && Soft && Plane) // without the material (import_art.py makes it) nothing is drawn
	{
		Smoke->Pieces->SetStaticMesh(Plane);
		Smoke->Pieces->SetMaterial(0, Soft);
		for (int32 i = 0; i < Count; ++i)
		{
			Smoke->Pieces->AddInstance(FTransform(FQuat::Identity, FVector(0, 0, -5000.f), FVector(0.001f)), true);
		}
	}
	return Smoke;
}

void ACarSmoke::Puff(const FVector& At, const FVector& Speed, float Size, float Dark, float Dense)
{
	FPuff& P = Puffs[Next];
	Next = (Next + 1) % Count;
	P.At = At;
	P.Speed = Speed + FVector(FMath::FRandRange(-40.f, 40.f), FMath::FRandRange(-40.f, 40.f), FMath::FRandRange(40.f, 90.f));
	P.Age = 0.f;
	P.Life = FMath::FRandRange(1.1f, 1.8f);
	P.Size = Size;
	P.Dark = Dark;
	P.Dense = Dense;
	bShown = true;
}

void ACarSmoke::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!bShown || !Player || Pieces->GetInstanceCount() < Count)
	{
		return;
	}
	FVector Eye;
	FRotator View;
	Player->GetPlayerViewPoint(Eye, View);
	bShown = false;
	for (int32 i = 0; i < Count; ++i)
	{
		FPuff& P = Puffs[i];
		P.Age += Dt;
		const float T = P.Age / P.Life;
		if (T >= 1.f)
		{
			Pieces->UpdateInstanceTransform(i, FTransform(FQuat::Identity, FVector(0, 0, -5000.f), FVector(0.001f)), true, false, true);
			continue;
		}
		bShown = true;
		P.At += P.Speed * Dt;
		P.Speed *= FMath::Exp(-1.6f * Dt);
		const float Across = P.Size * (1.f + 2.6f * FMath::Sqrt(T));
		const FQuat Turn = FRotationMatrix::MakeFromZ(Eye - P.At).ToQuat(); // the plane looks along Z
		Pieces->UpdateInstanceTransform(i, FTransform(Turn, P.At, FVector(Across / 100.f)), true, false, true);
		Pieces->SetCustomDataValue(i, 0, P.Dense * FMath::Min(1.f, T * 12.f) * FMath::Square(1.f - T), false);
		Pieces->SetCustomDataValue(i, 1, P.Dark, false);
	}
	Pieces->UpdateBounds(); // or the pieces are left out as if they were still under the city
	Pieces->MarkRenderStateDirty();
}
