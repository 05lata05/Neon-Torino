// The realistic look of a FWalkingBody: one skinned mesh (art/tools/build_real_people.py, from the Microsoft Rocketbox avatars)
// whose nine bones follow the nine parts of the body, which stay there without meshes. So every pose of the game, written
// for the parts, works for both looks. Console: nt.RealPeople 0 none, 1 the looks that have a model, 2 everybody (to measure).
#pragma once

#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "PersonMesh.generated.h"

class UStaticMeshComponent;

// the joints of a model: cm; Side, Fore: of the shoulders, from the middle and forwards
struct FRealPerson
{
	const TCHAR* Name;
	float Height, Side, Fore;
};

UCLASS()
class NEONTORINO_API UPersonMeshComponent : public UPoseableMeshComponent
{
	GENERATED_BODY()

public:
	UPersonMeshComponent();

	// the model for a look (an adult, modulo FWalkingBody::NumLooks, or a child); null: it has none, or is not wanted
	static const FRealPerson* ModelOf(int32 Look);
	static USkeletalMesh* Load(const FRealPerson& Model);

	// Parts: trunk; thighs, upper arms; shins, forearms, as in FWalkingBody (right, left)
	void Follow(const TArray<UStaticMeshComponent*>& InParts, USkeletalMesh* Mesh);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	TArray<int32> Bones; // of each part
	TArray<FTransform> Shown; // relative transforms of the parts in the pose now on screen

	void Pose();
};
