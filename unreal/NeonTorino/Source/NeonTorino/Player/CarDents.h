// What a crash does to the look of a car: the metal is pushed in where the blow lands, the panes and lamps near it crack.
// Takes the place of the body of any car of Transit/CarModels (the player's, or one of the traffic), hidden underneath while
// dented; Clear gives the new body back. The metal is split into small triangles only round the blow.
// Needs the triangles in the memory of the game: unreal/scripts/import_art.py imports the bodies of the cars so.
//
// Invented details: how deep and how wide; no real car was crashed.
#pragma once

#include "CoreMinimal.h"
#include "ProceduralMeshComponent.h"
#include "CarDents.generated.h"

class UStaticMeshComponent;

UCLASS()
class UCarDents : public UProceduralMeshComponent
{
	GENERATED_BODY()

public:
	// Where: point of the world; Push: the way the car is thrown; Strength: m/s it gained or lost at once;
	// Width: cm from Where to the farthest touch (a wall takes the whole front, a pole a piece of it). The first of the
	// bodies is the metal the blow meets first, the others (the glass of the car the game starts with) follow it
	static void Blow(TConstArrayView<UStaticMeshComponent*> Bodies, const FVector& Where, const FVector& Push, float Strength, float Width = 0.f);
	static void Blow(UStaticMeshComponent* Body, const FVector& Where, const FVector& Push, float Strength) { Blow(MakeArrayView(&Body, 1), Where, Push, Strength); }
	// a car that was already damaged, taken out of the garage: old blows, always the same for the same health
	static void Old(TConstArrayView<UStaticMeshComponent*> Bodies, float Health);
	static void Clear(UStaticMeshComponent* Body);
	static UCarDents* Of(const UStaticMeshComponent* Body);

	// for the tests
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Car")
	float GetDeepest() const { return Deepest; } // cm
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Car")
	int32 GetCracked() const { return Parts.IsEmpty() ? 0 : Parts.Last().Index.Num() / 3; } // triangles of broken glass

private:
	struct FPart
	{
		TArray<FVector> At, New, Normal; // At: where the metal is; New: where it was when the car was new
		TArray<FVector2D> UV;
		TArray<int32> Index;
		bool bGlass = false, bLamp = false, bChanged = true;
	};
	TArray<FPart> Parts; // one for each material; the last one: broken glass
	float Deepest = 0.f, LastBlow = -10.f;

	bool Copy(const UStaticMeshComponent* Body);
	bool Meet(FVector& P, const FVector& N, float Strength, float Width) const; // moves P to where the metal begins
	void Dent(const FVector& P, const FVector& N, float Strength, float Width); // in the space of the car
	void Split(FPart& Part, const FVector& P, float Reach);
	void Crack(FPart& Part, const FVector& P, float Reach, bool bWholePane);
	void Smooth(FPart& Part);
	void Show();
};
