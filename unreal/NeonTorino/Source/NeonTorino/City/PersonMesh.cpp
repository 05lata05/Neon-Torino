#include "PersonMesh.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "WalkingBody.h"

namespace
{
	TAutoConsoleVariable<int32> RealPeople(TEXT("nt.RealPeople"), 1, TEXT("Realistic people: 0 none, 1 the looks that have a model, 2 everybody"));

	// printed by art/tools/build_real_people.py
	constexpr FRealPerson Man = {TEXT("SK_Real_Man"), 178.f, 20.72f, -2.5f};
	constexpr FRealPerson Woman = {TEXT("SK_Real_Woman"), 168.f, 16.58f, -5.83f};
	constexpr FRealPerson Boy = {TEXT("SK_Real_Boy"), 128.f, 14.85f, -1.79f};

	const TCHAR* const BoneNames[9] = {TEXT("Trunk"), TEXT("R_Thigh"), TEXT("L_Thigh"), TEXT("R_Arm"), TEXT("L_Arm"), TEXT("R_Shin"), TEXT("L_Shin"), TEXT("R_Forearm"), TEXT("L_Forearm")};
}

UPersonMeshComponent::UPersonMeshComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork; // after whoever moves the parts
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetGenerateOverlapEvents(false);
	bVisibleInRayTracing = false;
}

const FRealPerson* UPersonMeshComponent::ModelOf(int32 Look)
{
	const int32 Mode = RealPeople.GetValueOnGameThread();
	const bool bChild = FWalkingBody::IsChild(Look);
	const int32 Who = bChild ? Look : Look % FWalkingBody::NumLooks;
	if (Mode >= 2)
	{
		// B, E and G are the women (art/ASSETS.md)
		return bChild ? &Boy : Who == 1 || Who == 4 || Who == 6 ? &Woman : &Man;
	}
	return Mode < 1 ? nullptr : Who == 3 ? &Man : Who == 1 ? &Woman : Who == 9 ? &Boy : nullptr;
}

USkeletalMesh* UPersonMeshComponent::Load(const FRealPerson& Model)
{
	// where unreal/scripts/import_people.py puts them
	const FString Name = Model.Name;
	return LoadObject<USkeletalMesh>(nullptr, *(TEXT("/Game/Art/RealPeople/") + Name + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
}

void UPersonMeshComponent::Follow(const TArray<UStaticMeshComponent*>& InParts, USkeletalMesh* Mesh)
{
	Parts.Reset();
	Bones.Reset();
	Shown.Reset();
	SetSkinnedAssetAndUpdate(Mesh);
	for (int32 i = 0; i < InParts.Num() && Mesh; ++i)
	{
		Parts.Add(InParts[i]);
		Bones.Add(Mesh->GetRefSkeleton().FindBoneIndex(BoneNames[i]));
	}
	SetComponentTickEnabled(Mesh != nullptr);
	if (Mesh && IsRegistered())
	{
		Pose();
	}
}

void UPersonMeshComponent::Pose()
{
	const USkinnedAsset* Mesh = GetSkinnedAsset();
	if (!Mesh || Parts.Num() < 9 || !Parts[0])
	{
		return;
	}
	TArray<FTransform, TInlineAllocator<9>> Now;
	bool bSame = Shown.Num() == Parts.Num();
	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		Now.Add(Parts[i]->GetRelativeTransform());
		bSame = bSame && Shown[i].Equals(Now[i], 0.0005f);
	}
	if (bSame)
	{
		return;
	}
	Shown.Reset();
	Shown.Append(Now);

	const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
	const TArray<FTransform>& Rest = Skeleton.GetRefBonePose();
	if (BoneSpaceTransforms.Num() != Rest.Num())
	{
		return;
	}
	// the rest pose in the space of the component: every joint is the father's, then its own
	TArray<FTransform, TInlineAllocator<16>> Still, Moved;
	for (int32 b = 0; b < Rest.Num(); ++b)
	{
		const int32 Up = Skeleton.GetParentIndex(b);
		Still.Add(Up == INDEX_NONE ? Rest[b] : Rest[b] * Still[Up]);
	}
	Moved = Still;
	FMatrix Of[9];
	for (int32 i = 0; i < 9; ++i)
	{
		const int32 On = i == 0 || i == 1 || i == 2 ? INDEX_NONE : i < 5 ? 0 : i - 4; // arms on the trunk, the lower halves on the upper ones
		Of[i] = On == INDEX_NONE ? Now[i].ToMatrixWithScale() : Now[i].ToMatrixWithScale() * Of[On];
		if (!Still.IsValidIndex(Bones[i]))
		{
			continue;
		}
		// the parts of the right side are mirrored, the bones are not: undoing the mirror first leaves a plain turn
		const bool bMirror = i % 2 == 1;
		const FMatrix Turn = bMirror ? FScaleMatrix(FVector(1.f, -1.f, 1.f)) * Of[i] : Of[i];
		const FQuat Q = FQuat(Turn.RemoveTranslation()).GetNormalized();
		// the origin of the trunk is between the feet, that of its bone at the hips
		const FVector Joint = i == 0 ? FVector(Turn.TransformPosition(Still[Bones[0]].GetLocation())) : Turn.GetOrigin();
		Moved[Bones[i]] = FTransform(Q * Still[Bones[i]].GetRotation(), Joint, Still[Bones[i]].GetScale3D());
	}
	for (int32 b = 0; b < Rest.Num(); ++b)
	{
		const int32 Up = Skeleton.GetParentIndex(b);
		BoneSpaceTransforms[b] = Up == INDEX_NONE ? Moved[b] : Moved[b].GetRelativeTransform(Moved[Up]);
	}
	MarkRefreshTransformDirty();
}

void UPersonMeshComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	if (Parts.Num() && Parts[0] && IsVisible())
	{
		// whoever looks after the parts decides about shadow and distance
		if (CastShadow != Parts[0]->CastShadow)
		{
			SetCastShadow(Parts[0]->CastShadow);
		}
		if (LDMaxDrawDistance != Parts[0]->LDMaxDrawDistance)
		{
			SetCullDistance(Parts[0]->LDMaxDrawDistance);
		}
		Pose();
		Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	}
}
