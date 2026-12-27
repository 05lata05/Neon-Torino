#include "WalkingBody.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"

namespace
{
	// art/ASSETS.md, A6: names, heights, half distance of the shoulders; joints for someone 1.75 m tall
	const TCHAR* const PersonNames[FWalkingBody::NumLooks] = {TEXT("SM_Person_A"), TEXT("SM_Person_B"), TEXT("SM_Person_C"), TEXT("SM_Person_D"),
		TEXT("SM_Person_E"), TEXT("SM_Person_F"), TEXT("SM_Person_G"), TEXT("SM_Person_H")};
	constexpr float PersonHeights[FWalkingBody::NumLooks] = {178.f, 168.f, 175.f, 166.f, 170.f, 182.f, 161.f, 173.f};
	constexpr float ShoulderSides[FWalkingBody::NumLooks] = {18.8f, 16.6f, 18.8f, 18.8f, 16.6f, 18.8f, 16.6f, 18.8f};
	constexpr float HipSide = 9.5f, HipUp = 90.f, ShoulderUp = 140.f, Thigh = 43.f;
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

bool FWalkingBody::Build(AActor* Owner, USceneComponent* Parent, int32 Look, float Feet, int32 Clothes)
{
	const int32 Who = Look % NumLooks;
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
	auto Part = [Owner, Clothes](UStaticMesh* Mesh, USceneComponent* On, const FVector& At, bool bMirror)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetupAttachment(On);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRelativeLocation(At);
		C->SetRelativeScale3D(FVector(1.f, bMirror ? -1.f : 1.f, 1.f));
		Dye(*C, Clothes);
		C->RegisterComponent();
		return C;
	};
	Trunk = Part(Body, Parent, FVector(0.f, 0.f, Feet), false);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLeg = i < 2, bLeft = i % 2 == 1;
		const FVector At(0.f, (bLeg ? HipSide : ShoulderSides[Who]) * (bLeft ? -Size : Size), (bLeg ? HipUp : ShoulderUp) * Size);
		// the models are the left ones (Blender +X, Unreal −Y): mirrored on the right. Arms follow the trunk, legs do not
		Limbs.Add(bLeg ? Part(Upper[0], Parent, At + FVector(0.f, 0.f, Feet), !bLeft) : Part(Upper[1], Trunk, At, !bLeft));
		Lower.Add(Part(Under[bLeg ? 0 : 1], Limbs.Last(), FVector(0.f, 0.f, (bLeg ? -Thigh : -UpperArm) * Size), false));
	}
	Swing(0.f, 0.f);
	return true;
}

void FWalkingBody::Swing(float Walked, float Amount)
{
	if (Limbs.Num() < 4 || Lower.Num() < 4)
	{
		return;
	}
	const float Phase = Walked / StepCycle * 2.f * PI;
	const float Run = FMath::Clamp((Amount - 1.f) / 0.6f, 0.f, 1.f), Going = FMath::Min(Amount, 1.f);
	const float Stride = 23.f * Amount * FMath::Sin(Phase);
	// the hips sink as the legs open, and leave the ground a little when running
	const float Sink = HipUp * Size * (1.f - FMath::Cos(FMath::DegreesToRadians(Stride))) * (1.f - 0.6f * Run) - 5.f * Run * FMath::Square(FMath::Sin(Phase));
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

FVector FWalkingBody::Shoulder(bool bLeft) const { return FVector(0.f, bLeft ? -Side * Size : Side * Size, Ground + ShoulderUp * Size); }

void FWalkingBody::Reach(int32 Arm, float Front, float Below)
{
	const float A = UpperArm * Size, B = HandAt * Size;
	const float Far = FMath::Clamp(FMath::Sqrt(Front * Front + Below * Below), 12.f, A + B - 0.5f);
	const float Elbow = FMath::Acos((A * A + B * B - Far * Far) / (2.f * A * B)), Before = FMath::Acos((A * A + Far * Far - B * B) / (2.f * A * Far));
	Hold(Arm, FRotator(FMath::RadiansToDegrees(FMath::Atan2(Front, Below) - Before), 0.f, 0.f), 180.f - FMath::RadiansToDegrees(Elbow));
}

void FWalkingBody::HipsAt(float Up, float Lean)
{
	const FVector Hip(0.f, 0.f, HipUp * Size);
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
	HipsAt(Seat + 9.f, Lean); // the hip joint is above the seat
	Hold(0, FRotator(86.f, 0.f, 0.f), 86.f);
	Hold(1, FRotator(84.f, 0.f, 0.f), 80.f);
}

void FWalkingBody::Ride(float Seat, float Turned)
{
	if (Limbs.Num() < 4)
	{
		return;
	}
	HipsAt(Seat + 9.f, 14.f);
	for (int32 i = 0; i < 2; ++i)
	{
		// the foot goes round with the pedal: 17 cm around the axle, 25 cm ahead of the hip
		const float Angle = FMath::DegreesToRadians(Turned + 180.f * i);
		const float Front = 18.f + 15.f * FMath::Cos(Angle), Below = Seat + 9.f - 29.f - 9.f - 12.f * FMath::Sin(Angle);
		const float A = Thigh * Size, C = (HipUp - Thigh) * Size - 7.f;
		const float Far = FMath::Clamp(FMath::Sqrt(Front * Front + Below * Below), 20.f, A + C - 0.5f);
		const float Knee = FMath::Acos((A * A + C * C - Far * Far) / (2.f * A * C)), Before = FMath::Acos((A * A + Far * Far - C * C) / (2.f * A * Far));
		Hold(i, FRotator(FMath::RadiansToDegrees(FMath::Atan2(Front, Below) + Before), 0.f, 0.f), 180.f - FMath::RadiansToDegrees(Knee));
	}
}
