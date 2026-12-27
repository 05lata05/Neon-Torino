// Things to do inside the places one can enter, on foot, with F on a ring of light: a kebab at Romo (then one runs faster for a while),
// a candle to Santa Rita, five penalties in the stadium, five free throws on the court of via Tina Anselmi, two lengths in
// the Palazzo del Nuoto, a dive from the ten metres of the Piscina Monumentale, an hour with a book in the library of Parco Rignon,
// fifty metres at Aquatica, a hundred at Torino Nuoto, free throws in the gym of Piscina Sebastopoli, the sauna of Aquatica.
// Penalties, throws and dive: F again when the mark is in the green. The swim: A and D in turn, one stroke each.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. A record beaten is paid; records are saved.
//
// Real data: where the places are (art/placements.json and the scripts in art/tools that draw them). Invented details: every game,
// its rules, prices and prizes, the goalkeeper; nobody plays such games in the real places.
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "CityActivities.generated.h"

class ADeliverySystem;
class AOnFootPlayer;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMeshComponent;

enum class EActivity : uint8
{
	Kebab,
	Candle,
	Penalties,
	Throws,
	Swim,
	Dive,
	Book,
	SwimAquatica, // the records are saved by number: new ones go at the end
	SwimNuoto,
	ThrowsGym,
	Sauna,
	PenaltiesFiladelfia,
	Num
};

UCLASS()
class UNeonTorinoRecords : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<int32> Best; // by EActivity: goals, baskets, tenths of a second, marks
};

UCLASS()
class ACityActivities : public AActor
{
	GENERATED_BODY()

public:
	ACityActivities();

	virtual void Tick(float DeltaSeconds) override;

	// F: starts what the ring under the player offers, then every shot. False: nothing here
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Activities")
	bool Press();

	// a stroke of the swimmer: they count only when left and right take turns
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Activities")
	void Stroke(bool bLeft);

	// for the HUD
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Activities")
	bool IsPlaying() const { return Now != EActivity::Num; }

	// the mark that swings (0-1) and the green part of its bar; false when there is nothing to aim
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Activities")
	bool GetAim(float& Mark, float& From, float& To) const;

	// what to write, in the language of the player; empty: nothing
	FString GetWords(bool bItalian) const;

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Activities")
	int32 GetScore() const { return Score; }

	// for the tests: the place in the game (cm)
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Activities")
	FVector GetPlaceOf(int32 Index) const;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Activities")
	float Radius = 130.f; // cm

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Rings;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Ball;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Keeper;

	UPROPERTY()
	FWalkingBody KeeperBody;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UPointLightComponent> Flame;

	UPROPERTY()
	TObjectPtr<ADeliverySystem> Purse;

	UPROPERTY()
	TObjectPtr<AOnFootPlayer> Player; // who plays

	TArray<int32> Best;
	EActivity Here = EActivity::Num, Now = EActivity::Num, Last = EActivity::Num;
	int32 Round = 0, Score = 0, Prize = 0, Candles = 0, Side = 1;
	float Clock = 0.f, Flight = -1.f, SayTime = 0.f, Swum = 0.f, Pace = 0.f, Aimed = 0.f;
	bool bIn = false, bLeftNext = true, bPoor = false;

	int32 Rounds() const;
	FVector Target() const;
	void Shoot();
	void Finish();
	void LetGo();
	void Swim(float DeltaSeconds);
};
