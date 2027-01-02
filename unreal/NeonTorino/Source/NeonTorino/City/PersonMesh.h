// The realistic look of a FWalkingBody: one skinned mesh (art/tools/build_real_people.py, from the Microsoft Rocketbox avatars)
// whose nine bones follow the nine parts of the body, which stay there without meshes. So every pose of the game, written
// for the parts, works for both looks. Which model for which look: PersonMesh.cpp. Console: nt.RealPeople 0 gives everybody the
// jointed bodies back (for the people built from then on).
//
// Clothes follow the season, from the temperature of the day (ACityWeather::SetDay): short sleeves in summer, long ones in spring and
// autumn, in winter coats, padded jackets, scarves and hats in the street and long sleeves indoors. They are other meshes of the same
// person, with the same joints (art/tools/build_people_outfits.py), all invented. Who is on screen when the season changes does so when nobody
// looks; whoever comes into the scene is already right. Console: nt.Season 0 summer, 1 spring and autumn, 2 winter, -1 the date.
#pragma once

#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "WalkingBody.h"
#include "PersonMesh.generated.h"

class UStaticMeshComponent;
struct FCityDay;

enum class ESeason : uint8
{
	Warm,
	Mild,
	Cold
};

// the joints of a model: cm; Side, Fore: of the shoulders, from the middle and forwards; Back, Front: of the chest, under a backpack; Cold…: the same in winter clothes;
// bShort, bLong: there is a mesh with shorter sleeves for the summer, with longer ones for the other seasons
struct FRealPerson
{
	const TCHAR* Name;
	float Height, Side, Fore, Back, Front, ColdBack, ColdFront;
	bool bShort, bLong;
};

UCLASS()
class NEONTORINO_API UPersonMeshComponent : public UPoseableMeshComponent
{
	GENERATED_BODY()

public:
	UPersonMeshComponent();

	// the model for a look (an adult, modulo FWalkingBody::NumLooks, or a child) in some clothes; null: not wanted
	static const FRealPerson* ModelOf(int32 Look, int32 Clothes, EWearer Wearer);
	static USkeletalMesh* Load(const FRealPerson& Model, ESeason Season);
	static void SetDay(const FCityDay& Day); // the city dresses for it
	static ESeason SeasonOf(EWearer Wearer);

	// the clothes of the season on the joints Parts (see Follow); false, and nothing to see: no model
	bool Wear(const TArray<UStaticMeshComponent*>& InParts, const FRealPerson* Model, EWearer InWearer);
	// in or out of a house: the coat on or off
	void Change(EWearer InWearer);
	const FRealPerson* GetFace() const { return Face; }
	bool IsInCoat() const { return Worn == ESeason::Cold; }

	// Parts: trunk; thighs, upper arms; shins, forearms, as in FWalkingBody (right, left)
	void Follow(const TArray<UStaticMeshComponent*>& InParts, USkeletalMesh* Mesh);
	// after Wear: the colours of the bright clothes of the children (M_RealPerson) and of the winter ones (M_RealWinter)
	void Dye(int32 Clothes, bool bChild);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	TArray<int32> Bones; // of each part
	TArray<FTransform> Shown; // relative transforms of the parts in the pose now on screen

	const FRealPerson* Face = nullptr; // a row of the table, never freed
	EWearer Wearer = EWearer::Street;
	ESeason Worn = ESeason::Mild;
	int32 Jumped = 0;

	void Pose();
};
