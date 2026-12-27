#include "WalkingBody.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"

namespace
{
	// art/ASSETS.md, A6: names and heights; hips and shoulders for someone 1.75 m tall
	const TCHAR* const PersonNames[FWalkingBody::NumLooks] = {TEXT("SM_Person_A"), TEXT("SM_Person_B"), TEXT("SM_Person_C"), TEXT("SM_Person_D")};
	constexpr float PersonHeights[FWalkingBody::NumLooks] = {178.f, 168.f, 172.f, 166.f};
	constexpr float HipSide = 9.5f, HipUp = 90.f, ShoulderSide = 19.8f, ShoulderUp = 140.f;
	constexpr float StepCycle = 145.f; // cm walked in two steps

	UStaticMesh* LoadPart(const FString& Name)
	{
		// where unreal/scripts/import_art.py puts them
		return LoadObject<UStaticMesh>(nullptr, *(TEXT("/Game/Art/People/") + Name + TEXT(".") + Name));
	}
}

bool FWalkingBody::Build(AActor* Owner, USceneComponent* Parent, int32 Look, float Feet)
{
	const FString Name = PersonNames[Look % NumLooks];
	UStaticMesh* Body = LoadPart(Name);
	UStaticMesh* Leg = LoadPart(Name + TEXT("_Leg"));
	UStaticMesh* Arm = LoadPart(Name + TEXT("_Arm"));
	if (!Body || !Leg || !Arm)
	{
		return false;
	}
	const float K = PersonHeights[Look % NumLooks] / 175.f;
	auto Part = [&](UStaticMesh* Mesh, const FVector& At, bool bMirror)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetupAttachment(Parent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRelativeLocation(At + FVector(0.f, 0.f, Feet));
		C->SetRelativeScale3D(FVector(1.f, bMirror ? -1.f : 1.f, 1.f));
		C->RegisterComponent();
		return C;
	};
	Trunk = Part(Body, FVector::ZeroVector, false);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		const FVector At(0.f, (bLeg ? HipSide : ShoulderSide) * (bLeft ? -K : K), (bLeg ? HipUp : ShoulderUp) * K);
		// the models are the left ones (Blender +X, Unreal −Y): mirrored on the right
		Limbs.Add(Part(bLeg ? Leg : Arm, At, !bLeft));
	}
	return true;
}

void FWalkingBody::Swing(float Walked, float Amount)
{
	const float Wave = FMath::Sin(Walked / StepCycle * 2.f * PI) * Amount;
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		// opposite leg and arm go forward together
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		Limbs[i]->SetRelativeRotation(FRotator(Wave * (bLeg ? 24.f : 18.f) * (bLeft == bLeg ? 1.f : -1.f), 0.f, 0.f));
	}
}

void FWalkingBody::Hold(int32 Limb, const FRotator& Turn)
{
	if (Limbs.IsValidIndex(Limb))
	{
		Limbs[Limb]->SetRelativeRotation(Turn);
	}
}
