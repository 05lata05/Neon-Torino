#include "WalkingBody.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "PersonMesh.h"

namespace
{
	// art/ASSETS.md, A6: names, heights, half distance of the shoulders; joints for someone 1.75 m tall
	constexpr int32 AllLooks = FWalkingBody::NumLooks + FWalkingBody::NumChildren;
	const TCHAR* const PersonNames[AllLooks] = {TEXT("SM_Person_A"), TEXT("SM_Person_B"), TEXT("SM_Person_C"), TEXT("SM_Person_D"),
		TEXT("SM_Person_E"), TEXT("SM_Person_F"), TEXT("SM_Person_G"), TEXT("SM_Person_H"),
		TEXT("SM_Person_I"), TEXT("SM_Person_J"), TEXT("SM_Person_K"), TEXT("SM_Person_L")};
	constexpr float PersonHeights[AllLooks] = {178.f, 168.f, 175.f, 166.f, 170.f, 182.f, 161.f, 173.f, 128.f, 128.f, 128.f, 128.f};
	constexpr float ShoulderSides[AllLooks] = {18.8f, 16.6f, 18.8f, 18.8f, 16.6f, 18.8f, 16.6f, 18.8f, 15.f, 15.f, 15.f, 15.f};
	struct FJoints
	{
		float HipSide, HipUp, ShoulderUp, Thigh, UpperArm, HandAt;
	};
	// the children are not small adults (art/tools/build_children.py): also for 1.75 m, then scaled
	constexpr FJoints AdultJoints = {9.5f, 90.f, 140.f, 43.f, FWalkingBody::UpperArm, FWalkingBody::HandAt};
	constexpr FJoints ChildJoints = {8.f, 84.f, 134.f, 40.f, 26.5f, 31.5f};
	const FJoints& JointsOf(bool bChild) { return bChild ? ChildJoints : AdultJoints; }
	constexpr float HipOverSeat = 9.f; // cm
	constexpr int32 Smocks[] = {8, 11}; // I and L: the school smock is never dyed
	constexpr float StepCycle = 145.f; // cm walked in two steps

	// the same cut in other colours: which cloth takes the place of which
	const TCHAR* const Cloths[] = {TEXT("Navy"), TEXT("Beige"), TEXT("Wine"), TEXT("Grey"), TEXT("Sky"), TEXT("Green"), TEXT("Black"), TEXT("Red")};

	UStaticMesh* LoadPart(const FString& Name)
	{
		// where unreal/scripts/import_art.py puts them
		return LoadObject<UStaticMesh>(nullptr, *(TEXT("/Game/Art/People/") + Name + TEXT(".") + Name));
	}

	void Dye(UStaticMeshComponent& Part, int32 Clothes)
	{
		for (int32 i = 0; Clothes > 0 && i < Part.GetNumMaterials(); ++i)
		{
			const UMaterialInterface* Now = Part.GetMaterial(i);
			const FString Name = Now ? Now->GetName() : FString();
			for (int32 k = 0; k < int32(UE_ARRAY_COUNT(Cloths)); ++k)
			{
				if (Name == FString(TEXT("MI_Cloth_")) + Cloths[k])
				{
					const FString Other = FString(TEXT("MI_Cloth_")) + Cloths[(k + Clothes) % int32(UE_ARRAY_COUNT(Cloths))];
					const FString Path = Now->GetPathName().Replace(*Name, *Other);
					if (UMaterialInterface* Found = LoadObject<UMaterialInterface>(nullptr, *Path))
					{
						Part.SetMaterial(i, Found);
					}
					break;
				}
			}
		}
	}
}

bool FWalkingBody::Dress(int32 Look, int32 Clothes)
{
	if (Limbs.Num() < 4 || Lower.Num() < 4)
	{
		return false;
	}
	const int32 Who = IsChild(Look) ? Look : Look % NumLooks;
	const int32 Top = Who == Smocks[0] || Who == Smocks[1] ? 0 : Clothes;
	const FString Name = PersonNames[Who];
	UStaticMesh* Body = LoadPart(Name);
	UStaticMesh* Upper[2] = {LoadPart(Name + TEXT("_Leg")), LoadPart(Name + TEXT("_Arm"))};
	UStaticMesh* Under[2] = {LoadPart(Name + TEXT("_Shin")), LoadPart(Name + TEXT("_Forearm"))};
	if (!Body || !Upper[0] || !Upper[1] || !Under[0] || !Under[1])
	{
		return false;
	}
	bChild = IsChild(Look);
	const FJoints& J = JointsOf(bChild);
	Size = PersonHeights[Who] / 175.f;
	Side = ShoulderSides[Who];
	auto Wear = [](UStaticMeshComponent* C, UStaticMesh* Mesh, int32 Colour)
	{
		C->EmptyOverrideMaterials();
		C->SetStaticMesh(Mesh);
		Dye(*C, Colour);
	};
	Wear(Trunk, Body, Top);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		Wear(Limbs[i], Upper[bLeg ? 0 : 1], bLeg ? Clothes : Top);
		Wear(Lower[i], Under[bLeg ? 0 : 1], bLeg ? Clothes : Top);
		Limbs[i]->SetRelativeLocation(FVector(0.f, (bLeg ? J.HipSide : Side) * (bLeft ? -Size : Size), (bLeg ? J.HipUp : J.ShoulderUp) * Size + (bLeg ? Ground : 0.f)));
		Lower[i]->SetRelativeLocation(FVector(0.f, 0.f, (bLeg ? -J.Thigh : -J.UpperArm) * Size));
	}
	MakeReal(Trunk->GetOwner(), Trunk->GetAttachParent(), Look, Clothes);
	Swing(0.f, 0.f);
	return true;
}

bool FWalkingBody::MakeReal(AActor* Owner, USceneComponent* Parent, int32 Look, int32 Clothes)
{
	const FRealPerson* Model = UPersonMeshComponent::ModelOf(Look, Clothes, Wearer);
	if (!Model || !UPersonMeshComponent::Load(*Model, UPersonMeshComponent::SeasonOf(Wearer)))
	{
		if (Real)
		{
			Real->Wear({}, nullptr, Wearer);
		}
		return false;
	}
	// the joints of the model: the heights are those of every body, the shoulders its own
	const FJoints& J = JointsOf(bChild);
	Size = Model->Height / 175.f;
	Side = Model->Side / Size;
	TArray<UStaticMeshComponent*> Parts = {Trunk};
	Parts.Append(Limbs);
	Parts.Append(Lower);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		Limbs[i]->SetRelativeLocation(FVector(bLeg ? 0.f : Model->Fore, (bLeg ? J.HipSide : Side) * (bLeft ? -Size : Size), (bLeg ? J.HipUp : J.ShoulderUp) * Size + (bLeg ? Ground : 0.f)));
		Lower[i]->SetRelativeLocation(FVector(0.f, 0.f, (bLeg ? -J.Thigh : -J.UpperArm) * Size));
	}
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->SetStaticMesh(nullptr);
	}
	if (!Real)
	{
		Real = NewObject<UPersonMeshComponent>(Owner);
		Real->SetupAttachment(Parent);
		Real->RegisterComponent();
	}
	Real->Wear(Parts, Model, Wearer);
	Real->Dye(Clothes, bChild);
	return true;
}

void FWalkingBody::Wear(EWearer InWearer, int32 Look, int32 Clothes)
{
	Wearer = InWearer;
	if (!Real || !Real->GetFace())
	{
		return;
	}
	if (Real->GetFace() != UPersonMeshComponent::ModelOf(Look, Clothes, Wearer))
	{
		Dress(Look, Clothes);
	}
	else
	{
		Real->Change(Wearer);
	}
}

bool FWalkingBody::Build(AActor* Owner, USceneComponent* Parent, int32 Look, float Feet, int32 Clothes, EWearer InWearer)
{
	Wearer = InWearer;
	bChild = IsChild(Look);
	const FJoints& J = JointsOf(bChild);
	const int32 Who = bChild ? Look : Look % NumLooks;
	const int32 Top = Who == Smocks[0] || Who == Smocks[1] ? 0 : Clothes; // colour of trunk and arms
	const FString Name = PersonNames[Who];
	UStaticMesh* Body = LoadPart(Name);
	UStaticMesh* Upper[2] = {LoadPart(Name + TEXT("_Leg")), LoadPart(Name + TEXT("_Arm"))};
	UStaticMesh* Under[2] = {LoadPart(Name + TEXT("_Shin")), LoadPart(Name + TEXT("_Forearm"))};
	if (!Body || !Upper[0] || !Upper[1] || !Under[0] || !Under[1])
	{
		return false;
	}
	Size = PersonHeights[Who] / 175.f;
	Ground = Feet;
	Side = ShoulderSides[Who];
	auto Part = [Owner](UStaticMesh* Mesh, USceneComponent* On, const FVector& At, bool bMirror, int32 Colour)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetupAttachment(On);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRelativeLocation(At);
		C->SetRelativeScale3D(FVector(1.f, bMirror ? -1.f : 1.f, 1.f));
		Dye(*C, Colour);
		C->RegisterComponent();
		return C;
	};
	Trunk = Part(Body, Parent, FVector(0.f, 0.f, Feet), false, Top);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		const FVector At(0.f, (bLeg ? J.HipSide : Side) * (bLeft ? -Size : Size), (bLeg ? J.HipUp : J.ShoulderUp) * Size);
		// the models are the left ones (Blender +X, Unreal −Y): mirrored on the right. Arms follow the trunk, legs do not
		Limbs.Add(bLeg ? Part(Upper[0], Parent, At + FVector(0.f, 0.f, Feet), !bLeft, Clothes) : Part(Upper[1], Trunk, At, !bLeft, Top));
		Lower.Add(Part(Under[bLeg ? 0 : 1], Limbs.Last(), FVector(0.f, 0.f, (bLeg ? -J.Thigh : -J.UpperArm) * Size), false, bLeg ? Clothes : Top));
	}
	MakeReal(Owner, Parent, Look, Clothes);
	Swing(0.f, 0.f);
	return true;
}

void FWalkingBody::Swing(float Walked, float Amount)
{
	if (Limbs.Num() < 4 || Lower.Num() < 4)
	{
		return;
	}
	const float HipUp = JointsOf(bChild).HipUp;
	// shorter legs, shorter steps; adults keep theirs, whatever their height
	const float Phase = Walked / (bChild ? StepCycle * Size : StepCycle) * 2.f * PI;
	const float Run = FMath::Clamp((Amount - 1.f) / 0.6f, 0.f, 1.f), Going = FMath::Min(Amount, 1.f);
	const float Stride = 23.f * Amount * FMath::Sin(Phase);
	// the hips sink as the legs open, and leave the ground a little when running
	const float Sink = HipUp * Size * (1.f - FMath::Cos(FMath::DegreesToRadians(Stride))) * (1.f - 0.6f * Run) - (bChild ? 5.f * Size : 5.f) * Run * FMath::Square(FMath::Sin(Phase));
	const FRotator Lean(-2.f * Going - 9.f * Run, 5.f * Going * FMath::Sin(Phase), 0.f);
	const FVector Hip(0.f, 0.f, HipUp * Size);
	Trunk->SetRelativeLocationAndRotation(FVector(0.f, 0.f, Ground - Sink) + Hip - Lean.RotateVector(Hip), Lean);
	for (int32 i = 0; i < 4; ++i)
	{
		// opposite leg and arm go forward together
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		const float Mine = Phase + (bLeft ? 0.f : PI), Way = FMath::Sin(Mine);
		if (bLeg)
		{
			// the knee bends while the leg comes forward
			const float Knee = 3.f * Going + (40.f * Going + 45.f * Run) * FMath::Square(FMath::Max(0.f, FMath::Cos(Mine - 0.35f)));
			FVector At = Limbs[i]->GetRelativeLocation();
			At.Z = Ground + HipUp * Size - Sink;
			Limbs[i]->SetRelativeLocationAndRotation(At, FRotator(23.f * Amount * Way + 6.f * Run, 0.f, 0.f));
			Lower[i]->SetRelativeRotation(FRotator(-Knee, 0.f, 0.f));
		}
		else
		{
			// a little away from the body
			Limbs[i]->SetRelativeRotation(FRotator(-19.f * Amount * Way + 2.f, 0.f, bLeft ? 3.f : -3.f));
			Lower[i]->SetRelativeRotation(FRotator(10.f + 9.f * Going * (1.f - 0.6f * Way) + 62.f * Run, 0.f, 0.f));
		}
	}
}

void FWalkingBody::Hold(int32 Limb, const FRotator& Turn, float Bend)
{
	if (Limbs.IsValidIndex(Limb) && Lower.IsValidIndex(Limb))
	{
		Limbs[Limb]->SetRelativeRotation(Turn);
		Lower[Limb]->SetRelativeRotation(FRotator(Limb < 2 ? -Bend : Bend, 0.f, 0.f));
	}
}

FVector FWalkingBody::Shoulder(bool bLeft) const { return FVector(0.f, bLeft ? -Side * Size : Side * Size, Ground + JointsOf(bChild).ShoulderUp * Size); }

FTransform FWalkingBody::BagFit(float Scale) const
{
	FTransform Fit(FQuat::Identity, FVector(0.f, 0.f, JointsOf(bChild).ShoulderUp * Size), FVector(Scale));
	if (const FRealPerson* Model = Real ? Real->GetFace() : nullptr)
	{
		const float ChestBack = Real->IsInCoat() ? Model->ColdBack : Model->Back, ChestFront = Real->IsInCoat() ? Model->ColdFront : Model->Front;
		// the model of the bag goes round a chest from -10 to 11.2 cm
		const float Wide = (ChestFront - ChestBack + 1.f) / 21.2f;
		Fit.SetScale3D(FVector(Wide, Scale, Scale));
		Fit.SetLocation(FVector(ChestFront + 0.5f - 11.2f * Wide, 0.f, Fit.GetLocation().Z));
	}
	return Fit;
}

float FWalkingBody::ShoulderOverSeat() const
{
	const FJoints& J = JointsOf(bChild);
	return (bChild ? HipOverSeat * Size : HipOverSeat) + (J.ShoulderUp - J.HipUp) * Size;
}

void FWalkingBody::Reach(int32 Arm, float Front, float Below)
{
	const FJoints& J = JointsOf(bChild);
	const float A = J.UpperArm * Size, B = J.HandAt * Size;
	const float Far = FMath::Clamp(FMath::Sqrt(Front * Front + Below * Below), 12.f, A + B - 0.5f);
	const float Elbow = FMath::Acos((A * A + B * B - Far * Far) / (2.f * A * B)), Before = FMath::Acos((A * A + Far * Far - B * B) / (2.f * A * Far));
	Hold(Arm, FRotator(FMath::RadiansToDegrees(FMath::Atan2(Front, Below) - Before), 0.f, 0.f), 180.f - FMath::RadiansToDegrees(Elbow));
}

void FWalkingBody::HipsAt(float Up, float Lean)
{
	const FVector Hip(0.f, 0.f, JointsOf(bChild).HipUp * Size);
	const FRotator Turn(-Lean, 0.f, 0.f);
	Trunk->SetRelativeLocationAndRotation(FVector(0.f, 0.f, Ground + Up) - Turn.RotateVector(Hip), Turn);
	for (int32 i = 0; i < 2; ++i)
	{
		FVector At = Limbs[i]->GetRelativeLocation();
		At.Z = Ground + Up;
		Limbs[i]->SetRelativeLocation(At);
	}
}

void FWalkingBody::Sit(float Seat, float Lean)
{
	if (Limbs.Num() < 4)
	{
		return;
	}
	if (bChild)
	{
		// the feet towards the floor: thighs sloping down from a chair that is high for them, knees up on a low one
		const float Up = Seat + HipOverSeat * Size, Shin = (ChildJoints.HipUp - ChildJoints.Thigh) * Size;
		const float Fold = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp((Up - Shin) / (ChildJoints.Thigh * Size), -0.1f, 0.24f)));
		HipsAt(Up, Lean);
		Hold(0, FRotator(Fold, 0.f, 0.f), Fold);
		Hold(1, FRotator(Fold - 2.f, 0.f, 0.f), Fold - 8.f);
		return;
	}
	HipsAt(Seat + HipOverSeat, Lean); // the hip joint is above the seat
	Hold(0, FRotator(86.f, 0.f, 0.f), 86.f);
	Hold(1, FRotator(84.f, 0.f, 0.f), 80.f);
}

void FWalkingBody::Ride(float Seat, float Turned)
{
	if (Limbs.Num() < 4)
	{
		return;
	}
	const FJoints& J = JointsOf(bChild);
	HipsAt(Seat + HipOverSeat, 14.f);
	for (int32 i = 0; i < 2; ++i)
	{
		// the foot goes round with the pedal: 17 cm around the axle, 25 cm ahead of the hip
		const float Angle = FMath::DegreesToRadians(Turned + 180.f * i);
		const float Front = 18.f + 15.f * FMath::Cos(Angle), Below = Seat + HipOverSeat - 29.f - 9.f - 12.f * FMath::Sin(Angle);
		const float A = J.Thigh * Size, C = (J.HipUp - J.Thigh) * Size - 7.f;
		const float Far = FMath::Clamp(FMath::Sqrt(Front * Front + Below * Below), 20.f, A + C - 0.5f);
		const float Knee = FMath::Acos((A * A + C * C - Far * Far) / (2.f * A * C)), Before = FMath::Acos((A * A + Far * Far - C * C) / (2.f * A * Far));
		Hold(i, FRotator(FMath::RadiansToDegrees(FMath::Atan2(Front, Below) + Before), 0.f, 0.f), 180.f - FMath::RadiansToDegrees(Knee));
	}
}
