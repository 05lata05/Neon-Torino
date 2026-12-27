// A person made of the three meshes of art/ASSETS.md (A6: trunk with head, leg, arm), whose legs and arms swing with the
// distance walked. Used by the passers-by (City/CityPeople) and by the player on foot (Player/OnFootPlayer).
#pragma once

#include "CoreMinimal.h"
#include "WalkingBody.generated.h"

class AActor;
class USceneComponent;
class UStaticMeshComponent;

USTRUCT()
struct FWalkingBody
{
	GENERATED_BODY()

	static constexpr int32 RightArm = 2, LeftArm = 3; // of Limbs
	static constexpr int32 NumLooks = 4; // SM_Person_A … SM_Person_D

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Trunk = nullptr;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Limbs; // right leg, left leg, right arm, left arm

	// hangs the meshes on Parent; Feet: height of the ground from Parent's origin (cm, negative for a capsule).
	// False when the art is not imported yet
	bool Build(AActor* Owner, USceneComponent* Parent, int32 Look, float Feet);

	// Walked: distance (cm); Amount: 0 standing … 1 walking … 1.6 running
	void Swing(float Walked, float Amount);
	// one limb held still, turned from where it hangs (pitch 90: straight ahead); after Swing
	void Hold(int32 Limb, const FRotator& Turn);
};
