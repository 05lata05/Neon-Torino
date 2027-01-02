// A person made of the nine meshes of art/ASSETS.md (A6: trunk with head, and a thigh, shin, upper arm and forearm used
// twice, mirrored), whose limbs turn at hip, knee, shoulder and elbow with the distance walked. Used by the passers-by
// (City/CityPeople), the passenger of the taxi, the goalkeeper and the player on foot (Player/OnFootPlayer).
#pragma once

#include "CoreMinimal.h"
#include "WalkingBody.generated.h"

class AActor;
class UPersonMeshComponent;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

// where somebody is, for the clothes of the season (City/PersonMesh): in the street, in a heated room, or always in the same ones
enum class EWearer : uint8
{
	Street,
	Indoors,
	Always
};

USTRUCT()
struct FWalkingBody
{
	GENERATED_BODY()

	static constexpr int32 RightArm = 2, LeftArm = 3; // of Limbs and Lower
	static constexpr int32 NumLooks = 8; // the adults, SM_Person_A … SM_Person_H
	static constexpr int32 FirstChild = 8, NumChildren = 4; // SM_Person_I … SM_Person_L, 1.28 m tall: girl, boy, girl, boy
	static constexpr float UpperArm = 29.f, HandAt = 34.f; // cm, adults: shoulder to elbow, elbow to the middle of the hand

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Trunk = nullptr;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Limbs; // right thigh, left thigh, right upper arm, left upper arm

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Lower; // hanging from them: shins with the shoes, forearms with the hands

	// the realistic look, when this person has one (City/PersonMesh): then the parts have no meshes and only carry the pose
	UPROPERTY()
	TObjectPtr<UPersonMeshComponent> Real = nullptr;

	// hangs the meshes on Parent; Feet: height of the ground from Parent's origin (cm, negative for a capsule).
	// Clothes: 0 as modelled, else another colour of coat and trousers (school smocks keep theirs). Look: an adult, modulo
	// NumLooks, or FirstChild … FirstChild + NumChildren - 1. False when the art is not imported yet
	bool Build(AActor* Owner, USceneComponent* Parent, int32 Look, float Feet, int32 Clothes = 0, EWearer InWearer = EWearer::Street);

	// another person in the same place; false as above, and nothing changes
	bool Dress(int32 Look, int32 Clothes);
	// indoors or out from now on; before giving things to carry. Look, Clothes: as in Build. Whoever reappears in another season may
	// have another face, so only for somebody out of sight
	void Wear(EWearer InWearer, int32 Look, int32 Clothes);

	// Walked: distance (cm); Amount: 0 standing … 1 walking … 1.6 running
	void Swing(float Walked, float Amount);
	// one limb held still, turned from where it hangs (pitch 90: straight ahead), its elbow or knee bent; after Swing
	void Hold(int32 Limb, const FRotator& Turn, float Bend = 0.f);

	// the hand of an arm (2, 3) brought to a point in front of its shoulder and below it (cm)
	void Reach(int32 Arm, float Front, float Below);
	// on a chair whose seat is Seat cm up; Lean: forwards, degrees. After it Reach moves the arms
	void Sit(float Seat, float Lean = 0.f);
	// on a bicycle, its saddle at Seat cm; Turned: of the pedals, degrees
	void Ride(float Seat, float Turned);
	float GetSize() const { return Size; }
	// how far the shoulders of someone sitting upright are above the seat (cm): Reach measures Below from there
	float ShoulderOverSeat() const;
	FVector Shoulder(bool bLeft) const; // from the origin of the parent, standing

	// where a backpack (SM_Life_Backpack), Scale times as big, hangs on Trunk: its straps on the chest of whoever wears it
	FTransform BagFit(float Scale = 1.f) const;

	static bool IsChild(int32 Look) { return Look >= FirstChild && Look < FirstChild + NumChildren; }
	static bool IsOld(int32 Look) { return !IsChild(Look) && (Look % NumLooks == 3 || Look % NumLooks == 6); }

private:
	float Size = 1.f, Ground = 0.f, Side = 18.f;
	bool bChild = false;
	void HipsAt(float Up, float Lean);
	bool MakeReal(AActor* Owner, USceneComponent* Parent, int32 Look, int32 Clothes);
	EWearer Wearer = EWearer::Street;
};
