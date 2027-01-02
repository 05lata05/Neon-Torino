#include "PersonMesh.h"

#include "CityCalendar.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "WalkingBody.h"

namespace
{
	TAutoConsoleVariable<int32> RealPeople(TEXT("nt.RealPeople"), 1, TEXT("Realistic people: 0 jointed bodies, 1 skinned ones"));

	TAutoConsoleVariable<int32> ForcedSeason(TEXT("nt.Season"), -1, TEXT("Clothes of the realistic people: -1 by the date, 0 summer, 1 spring and autumn, 2 winter"));

	// the days on which the city changes clothes, by the highest temperature
	constexpr float ColdUnder = 13.f, WarmOver = 23.5f;
	ESeason CitySeason = ESeason::Mild;
	int32 LastDay = -2; // none yet
	int32 Jumps = 0; // how many times the date was moved by hand: then nobody waits for being out of sight

	enum EModel : int32 { Man, Woman, Boy, BoyB, Girl, GirlB, WomanB01, WomanB02, WomanA01, WomanA04, WomanA05, WomanA07, WomanA08, WomanA09, WomanA13, ManA02, ManA04, ManA05, ManA06, ManA07, ManA08, ManA10, ManA12, ManA13, ManA14, ManA20 };
	// printed by art/tools/build_real_people.py; the chest in winter clothes and which others there are, by art/tools/build_people_outfits.py
	constexpr FRealPerson Models[] = {
		{TEXT("SK_Real_Man"), 177.0f, 20.6f, -2.49f, -11.4f, 13.0f, -13.5f, 17.8f, false, false}, // Male_Adult_03, 7200 triangles
		{TEXT("SK_Real_Woman"), 167.0f, 16.48f, -5.8f, -13.7f, 9.2f, -15.1f, 13.2f, false, false}, // Female_Adult_14, 8724 triangles
		{TEXT("SK_Real_Boy"), 128.0f, 14.85f, -1.79f, -8.1f, 8.8f, -10.1f, 10.9f, true, false}, // Male_Child_01, 6660 triangles
		{TEXT("SK_Real_BoyB"), 128.0f, 14.92f, -1.8f, -7.9f, 8.4f, -9.9f, 13.3f, false, true}, // Male_Child_02, 7310 triangles
		{TEXT("SK_Real_Girl"), 128.0f, 11.7f, -4.5f, -9.8f, 5.1f, -12.1f, 9.5f, true, false}, // Female_Child_01, 7102 triangles
		{TEXT("SK_Real_GirlB"), 128.0f, 11.66f, -4.49f, -12.5f, 6.1f, -12.0f, 7.5f, false, false}, // Female_Child_02, 6870 triangles
		{TEXT("SK_Real_WomanB01"), 167.0f, 16.52f, -5.81f, -14.8f, 10.6f, -15.9f, 13.6f, false, false}, // Business_Female_01, 8966 triangles
		{TEXT("SK_Real_WomanB02"), 166.0f, 16.53f, -5.81f, -14.2f, 9.3f, -15.3f, 13.3f, true, false}, // Business_Female_02, 8640 triangles
		{TEXT("SK_Real_WomanA01"), 167.0f, 16.49f, -5.8f, -13.2f, 9.1f, -15.6f, 13.1f, false, true}, // Female_Adult_01, 8732 triangles
		{TEXT("SK_Real_WomanA04"), 170.0f, 16.57f, -5.83f, -14.8f, 7.8f, -14.8f, 11.1f, false, false}, // Female_Adult_04, 9284 triangles
		{TEXT("SK_Real_WomanA05"), 167.0f, 16.56f, -5.82f, -14.6f, 9.2f, -15.8f, 10.7f, false, false}, // Female_Adult_05, 8288 triangles
		{TEXT("SK_Real_WomanA07"), 165.0f, 16.49f, -5.8f, -13.9f, 9.3f, -15.0f, 10.6f, false, false}, // Female_Adult_07, 8308 triangles
		{TEXT("SK_Real_WomanA08"), 167.0f, 16.57f, -5.83f, -12.5f, 9.9f, -14.9f, 12.1f, false, true}, // Female_Adult_08, 8276 triangles
		{TEXT("SK_Real_WomanA09"), 167.0f, 16.56f, -5.82f, -13.1f, 9.6f, -14.7f, 12.4f, false, false}, // Female_Adult_09, 9032 triangles
		{TEXT("SK_Real_WomanA13"), 168.0f, 16.51f, -5.8f, -13.3f, 9.5f, -15.5f, 13.7f, false, true}, // Female_Adult_13, 8708 triangles
		{TEXT("SK_Real_ManA02"), 179.0f, 20.66f, -2.49f, -12.0f, 13.3f, -14.7f, 15.9f, true, false}, // Male_Adult_02, 7312 triangles
		{TEXT("SK_Real_ManA04"), 183.0f, 20.6f, -2.49f, -13.3f, 13.0f, -13.3f, 17.4f, false, false}, // Male_Adult_04, 8684 triangles
		{TEXT("SK_Real_ManA05"), 178.0f, 20.66f, -2.49f, -14.0f, 15.3f, -14.0f, 18.4f, true, false}, // Male_Adult_05, 7836 triangles
		{TEXT("SK_Real_ManA06"), 179.0f, 20.56f, -2.48f, -11.7f, 12.2f, -14.6f, 15.2f, true, false}, // Male_Adult_06, 7456 triangles
		{TEXT("SK_Real_ManA07"), 178.0f, 20.57f, -2.48f, -12.1f, 12.4f, -14.3f, 14.8f, false, false}, // Male_Adult_07, 7588 triangles
		{TEXT("SK_Real_ManA08"), 179.0f, 20.63f, -2.49f, -12.4f, 12.0f, -15.1f, 17.3f, false, false}, // Male_Adult_08, 7364 triangles
		{TEXT("SK_Real_ManA10"), 179.0f, 20.56f, -2.48f, -13.1f, 11.3f, -15.4f, 14.3f, false, false}, // Male_Adult_10, 6732 triangles
		{TEXT("SK_Real_ManA12"), 177.0f, 20.61f, -2.49f, -13.4f, 12.8f, -16.4f, 18.4f, false, false}, // Male_Adult_12, 6722 triangles
		{TEXT("SK_Real_ManA13"), 177.0f, 20.62f, -2.49f, -12.9f, 13.9f, -14.6f, 15.2f, false, false}, // Male_Adult_13, 6710 triangles
		{TEXT("SK_Real_ManA14"), 176.0f, 20.61f, -2.49f, -11.1f, 12.8f, -12.5f, 16.4f, true, false}, // Male_Adult_14, 6842 triangles
		{TEXT("SK_Real_ManA20"), 177.0f, 20.63f, -2.49f, -12.6f, 12.4f, -15.2f, 15.4f, false, false}, // Male_Adult_20, 7120 triangles
	};

	// the models of each look, one after the other with the clothes. Looks (art/ASSETS.md): A beard and coat, B woman, C man, D old man,
	// E woman, F man, G old woman, H young man; I, K girls; J, L boys. The first of A has a beard, as City/RoomPeople expects.
	// In summer whoever has only heavy clothes gives way to somebody else, in the other seasons faces stay the same
	const TArray<int32>& Choice(int32 Who, bool bWarm)
	{
		static const TArray<int32> Summer[FWalkingBody::NumLooks] = {
			{ManA05, ManA14, ManA08, ManA02}, {WomanA08, WomanA13, WomanA01, WomanA13, WomanA08}, {ManA14, ManA08, ManA06, ManA02}, {ManA05, ManA14},
			{WomanA01, WomanA13, WomanA08, WomanA13}, {ManA08, ManA02, ManA14, ManA06}, {WomanB02}, {ManA06, ManA08, ManA02, ManA14}};
		static const TArray<int32> Lists[FWalkingBody::NumLooks + FWalkingBody::NumChildren] = {
			{ManA05, ManA07, ManA13, ManA02}, {Woman, WomanA07, WomanA01, WomanA09, WomanA04}, {ManA20, ManA08, ManA06, ManA12}, {Man, ManA14},
			{WomanA05, WomanB01, WomanA08, WomanA13}, {ManA08, ManA02, ManA07, ManA12}, {WomanB02}, {ManA04, ManA10, ManA06, ManA20},
			{Girl, Girl, Girl, GirlB, Girl}, {Boy, Boy, BoyB}, {Girl, GirlB, Girl, Girl, Girl}, {BoyB, Boy, Boy}};
		return bWarm && Who < FWalkingBody::NumLooks ? Summer[Who] : Lists[Who];
	}

	// linear: navy, black, charcoal, camel, olive, wine, cream, petrol; then the brighter ones of the children
	const FLinearColor Coats[] = {{0.03f, 0.045f, 0.10f}, {0.02f, 0.02f, 0.023f}, {0.09f, 0.09f, 0.10f}, {0.36f, 0.22f, 0.10f}, {0.08f, 0.09f, 0.04f}, {0.15f, 0.02f, 0.035f},
		{0.50f, 0.45f, 0.36f}, {0.03f, 0.10f, 0.13f}};
	const FLinearColor Bright[] = {{0.45f, 0.03f, 0.03f}, {0.03f, 0.12f, 0.42f}, {0.05f, 0.25f, 0.10f}, {0.50f, 0.28f, 0.02f}, {0.42f, 0.06f, 0.20f}, {0.03f, 0.05f, 0.14f},
		{0.02f, 0.28f, 0.32f}, {0.18f, 0.05f, 0.28f}};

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

void UPersonMeshComponent::SetDay(const FCityDay& Day)
{
	const bool bJump = Day.Index != LastDay && Day.Index != (LastDay + 1) % CityCalendar::Days;
	// from one day to the next the clothes change back only 1.5 degrees further on, or round the threshold it would be coats every other day
	const float Cold = ColdUnder + (!bJump && CitySeason == ESeason::Cold ? 1.5f : 0.f), Warm = WarmOver - (!bJump && CitySeason == ESeason::Warm ? 1.5f : 0.f);
	CitySeason = Day.Highest < Cold ? ESeason::Cold : Day.Highest > Warm ? ESeason::Warm : ESeason::Mild;
	Jumps += bJump;
	LastDay = Day.Index;
}

ESeason UPersonMeshComponent::SeasonOf(EWearer Wearer)
{
	const int32 Forced = ForcedSeason.GetValueOnGameThread();
	const ESeason Now = Forced >= 0 ? ESeason(FMath::Min(Forced, 2)) : CitySeason;
	// indoors winter is long sleeves without a coat
	return Wearer == EWearer::Always || (Wearer == EWearer::Indoors && Now == ESeason::Cold) ? ESeason::Mild : Now;
}

const FRealPerson* UPersonMeshComponent::ModelOf(int32 Look, int32 Clothes, EWearer Wearer)
{
	if (RealPeople.GetValueOnGameThread() < 1)
	{
		return nullptr;
	}
	const TArray<int32>& Some = Choice(FWalkingBody::IsChild(Look) ? Look : Look % FWalkingBody::NumLooks, SeasonOf(Wearer) == ESeason::Warm);
	return &Models[Some[FMath::Abs(Clothes) % Some.Num()]];
}

void UPersonMeshComponent::Dye(int32 Clothes, bool bChild)
{
	SetCustomPrimitiveDataFloat(0, bChild ? float(Clothes % 8) / 8.f : 0.f);
	// people with the same face and another number have another coat; the wool is never of the colour of the coat
	const int32 Coat = (FMath::Abs(Clothes) * 3 + (Face ? int32(Face - Models) * 5 : 0)) % 8, Wool = (Coat + 1 + (FMath::Abs(Clothes) + Coat) % 7) % 8;
	SetCustomPrimitiveDataVector4(1, FVector4(bChild ? Bright[Coat] : Coats[Coat]));
	SetCustomPrimitiveDataVector4(5, FVector4(bChild || Clothes % 3 == 0 ? Bright[Wool] : Coats[Wool]));
}

USkeletalMesh* UPersonMeshComponent::Load(const FRealPerson& Model, ESeason Season)
{
	// where unreal/scripts/import_people.py puts them
	auto Find = [](const FString& Name) { return LoadObject<USkeletalMesh>(nullptr, *(TEXT("/Game/Art/RealPeople/") + Name + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	const TCHAR* Letter = Season == ESeason::Cold ? TEXT("W") : Season == ESeason::Mild && Model.bLong ? TEXT("L") : Season == ESeason::Warm && Model.bShort ? TEXT("S") : TEXT("");
	USkeletalMesh* Mesh = Find(FString(Model.Name) + Letter);
	return Mesh || !*Letter ? Mesh : Find(Model.Name);
}

bool UPersonMeshComponent::Wear(const TArray<UStaticMeshComponent*>& InParts, const FRealPerson* Model, EWearer InWearer)
{
	Face = Model;
	Wearer = InWearer;
	Worn = SeasonOf(Wearer);
	Jumped = Jumps;
	USkeletalMesh* Mesh = Model ? Load(*Model, Worn) : nullptr;
	Follow(Mesh ? InParts : TArray<UStaticMeshComponent*>(), Mesh);
	return Mesh != nullptr;
}

void UPersonMeshComponent::Change(EWearer InWearer)
{
	Wearer = InWearer;
	Jumped = Jumps;
	if (Face && Worn != SeasonOf(Wearer))
	{
		const TArray<UStaticMeshComponent*> Same(Parts);
		Wear(Same, Face, Wearer);
	}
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
		// another season: the same person in other clothes, out of sight, unless the date was moved by hand
		if (Worn != SeasonOf(Wearer) && (Jumped != Jumps || ForcedSeason.GetValueOnGameThread() >= 0 || !WasRecentlyRendered(1.f)))
		{
			Change(Wearer);
		}
		else if (Worn == SeasonOf(Wearer))
		{
			Jumped = Jumps; // dressed right already: the next change waits until nobody looks
		}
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
