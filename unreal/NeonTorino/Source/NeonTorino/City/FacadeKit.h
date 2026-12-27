// Facade kit assembly (art/ASSETS.md, A4): places the kit pieces on the outer walls of the 1950s–70s apartment
// blocks of Santa Rita, floor by floor, from the layout in unreal/import/santa_rita_facades.json (written by
// tools/facade_kit.mjs, which holds the rules of which piece goes where), and the real shop signs on the sign band
// of the shop fronts.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand.
//
// Real data: the walls (the same footprints as the imported city), levels and heights, the mapped shops with their
// names and categories. Everything about which piece goes in which slot comes from the layout file.
// Placement: every piece is placed by its contract pivot (bottom-left corner seen from the street, wall plane at the
// pivot, front +X outwards) and stretched along the wall by the wall's `scale`, so the pieces fill it exactly.
//
// Mesh slots: one per kit piece. A slot left empty is filled at BeginPlay with the asset named in the layout file
// (SM_Facade_Window_Shutter…) imported by unreal/scripts/import_art.py anywhere under /Game/Art; if that is missing
// too, a placeholder is drawn.
// Variety: a plain window is one of WindowVariants (shutter down, low, half, up), chosen from its position, and all the
// balconies of a building are one of BalconyVariants, chosen from the building's index; the same at every start.
// Invented details (not in the data): which variant goes where; the placeholder shapes (balcony slab 1.1 m deep with a 1 m railing, dark shop
// window and entrance door slightly in front of the wall; plain windows and blank bays draw nothing by default,
// since the procedural facade material already draws the windows); the sign band of the shop front from 3.4 to 4.0 m
// up, the board's width (the shop front less 0.3 m) and its colour by category (the same as the street signs).
// Shops that get a sign here are skipped by ACityProps, so no shop has two signs.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SantaRitaData.h"
#include "FacadeKit.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;

// one piece type: its slot, its width in units, and its instances (made when first used): with collision on the
// ground floor, where cars and people can hit them, without on the floors above
struct FFacadePieceType
{
	TObjectPtr<UStaticMesh>* Slot = nullptr;
	FName ArtName;
	int32 Units = 1;
	UHierarchicalInstancedStaticMeshComponent* GroundInstances = nullptr;
	UHierarchicalInstancedStaticMeshComponent* UpperInstances = nullptr;
};

UCLASS()
class AFacadeKit : public AActor
{
	GENERATED_BODY()

public:
	AFacadeKit();

	// the layout of the kit pieces (relative to the project folder)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	FString LayoutFile = TEXT("../import/santa_rita_facades.json");

	// the gameplay data, only used to find the axis mapping (see SantaRitaData.h)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	FString DataFile = TEXT("../import/santa_rita_data.json");

	// the shops one can enter: the supermarkets in buildings without the kit get their front from here
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	FString ShopFile = TEXT("../import/santa_rita_shops.json");

	// -1: automatic (see SantaRitaData.h); 0..7: forced
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	int32 AxisMode = -1;

	// real shop signs on the shop fronts' sign band (ACityProps then skips those shops)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	bool bShopSigns = true;

	// placeholders for the empty slots (balconies, shop fronts, entrances)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	bool bPlaceholders = true;

	// also a placeholder pane for every plain window (about 340,000): to check the layout against the facades
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	bool bPlaceholderWindows = false;

	// pieces farther than this from the camera are not drawn (cm, 0: always drawn); the building walls stay
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit")
	float CullDistance = 40000.f;

	// W: SM_Facade_Window_Shutter, 1.5 m bay, one floor tall
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TObjectPtr<UStaticMesh> WindowMesh;

	// B: SM_Facade_FrenchWindow_Balcony, 3.0 m bay, one floor tall
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TObjectPtr<UStaticMesh> BalconyMesh;

	// S: SM_Facade_Ground_Shop, 4.5 m bay, ground floor (4.0 m) with the 0.6 m sign band at the top
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TObjectPtr<UStaticMesh> ShopMesh;

	// D: SM_Shop_Front, the same bay with an open door, in front of a room (City/ShopInteriors)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TObjectPtr<UStaticMesh> OpenShopMesh;

	// E: SM_Facade_Ground_Entrance, 3.0 m bay, ground floor
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TObjectPtr<UStaticMesh> EntranceMesh;

	// X: SM_Facade_Blank, 1.5 m bay (party walls)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TObjectPtr<UStaticMesh> BlankMesh;

	// other models for the W and B bays, mixed with WindowMesh and BalconyMesh; empty: the ones of art/ASSETS.md
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TArray<TObjectPtr<UStaticMesh>> WindowVariants;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Facade kit|Meshes")
	TArray<TObjectPtr<UStaticMesh>> BalconyVariants;

	// the OSM ids of the shops whose sign goes on a shop front (read from the layout file); used by ACityProps
	static TSet<FString> ShopsOnShopFronts(UWorld* World);

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TObjectPtr<UStaticMesh> Cube;

	FSantaRitaData Layout;
	float UnitCm = 150.f; // the kit's narrowest bay, from the layout file

	TMap<int32, FFacadePieceType> Pieces; // by piece letter (W, B, S, E, X)

	// placeholder instances (made when first used)
	UHierarchicalInstancedStaticMeshComponent* Slabs = nullptr;
	UHierarchicalInstancedStaticMeshComponent* Railings = nullptr;
	UHierarchicalInstancedStaticMeshComponent* Glass = nullptr;
	UHierarchicalInstancedStaticMeshComponent* Doors = nullptr;
	UHierarchicalInstancedStaticMeshComponent* Panes = nullptr;
	TMap<int32, UHierarchicalInstancedStaticMeshComponent*> Boards; // sign boards by colour index

	int32 BalconyStyle = 0; // of the building being placed: 0 BalconyMesh, then BalconyVariants
	TMap<UStaticMesh*, UHierarchicalInstancedStaticMeshComponent*> GroundVariants, UpperVariants;

	void ReadPieces();
	// the model of a bay: the slot's or one of its variants
	UStaticMesh* PickMesh(TCHAR Letter, UStaticMesh* Mesh, const FVector& Left) const;
	void FindArtMeshes();
	UHierarchicalInstancedStaticMeshComponent* MakeInstances(UStaticMesh* Mesh, bool bCollision);
	UHierarchicalInstancedStaticMeshComponent* MakePlaceholder(const FLinearColor& Colour, bool bCollision);

	// one piece of one floor: Left is its bottom-left corner seen from the street (world, cm), Along the unit vector
	// from there to its bottom-right corner, Out the outward normal, Width its stretched width and Height the floor's (cm)
	void PlacePiece(TCHAR Letter, bool bGround, const FVector& Left, const FVector& Along, const FVector& Out, float Width, float Height);
	void PlacePlaceholder(TCHAR Letter, const FVector& Left, const FVector& Along, const FVector& Out, float Width, float Height);
	void PlaceSign(const FString& Name, const FString& Category, const FVector& Left, const FVector& Along, const FVector& Out, float Width);
	void PlaceBuildings();
	int32 PlaceOwnFronts(); // of the shops of ShopFile marked `ownFront`
};
