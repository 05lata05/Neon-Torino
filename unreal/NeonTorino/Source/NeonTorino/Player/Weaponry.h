// Punches, a bat, a pistol, a shotgun and an armoured vest, and the shop that sells them: a ring of light on a street.
// Left button of the mouse to strike or shoot, right button to aim, Q or the wheel for the next weapon; in the ring the
// number keys buy. What was bought is kept from one game to the next.
//
// How it works: a shot is a line from the camera; a blow a short sweep in front of the player. Passers-by fall
// (City/CityPeople) and those around run away; cars are dented and, after enough of it, stop (Transit/CityTraffic); loose
// things are thrown. The first shot in the street calls the police; from three stars on they shoot back, and the vest
// takes four fifths of it.
// Weapons stay in the pocket indoors and in the real places modelled one by one (docs/REALISM.md, rule on real shops:
// no crimes there).
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; keys are read by ANeonTorinoPlayerController.
// Models: SM_Weapon_* of art/ASSETS.md (A6), found under /Game/Art; empty hands when they are missing.
// Real data: the street the shop stands on (OpenStreetMap road graph). Invented details: the shop and its name, weapons
// of no real make, prices, damage, everything else.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "Weaponry.generated.h"

class ACityPeople;
class ACityTraffic;
class ADeliverySystem;
class AOnFootPlayer;
class APlayerController;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

enum class EWeapon : uint8
{
	Fists,
	Bat,
	Pistol,
	Shotgun,
	Num
};

UCLASS()
class UNeonTorinoWeapons : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<int32> Owned;

	UPROPERTY()
	TArray<int32> Ammo;

	UPROPERTY()
	float Armour = 0.f;
};

UCLASS()
class AWeaponry : public AActor
{
	GENERATED_BODY()

public:
	AWeaponry();
	virtual void Tick(float DeltaSeconds) override;

	// the keys of a player on foot, once a frame while no menu is open
	void Keys(APlayerController* Who);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	void Choose(int32 Weapon);

	// one blow or one shot, if it is time; false: nothing happened
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	bool Attack();

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	void SetAiming(bool bNow) { bAiming = bNow; }

	// 0 bat, 1 pistol, 2 shotgun, 3 ammunition, 4 vest; only in the ring
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	bool Buy(int32 Item);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	FVector GetShop() const { return FVector(Place.X, Place.Y, 12.f); }

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	bool IsHere() const { return bHere; }
	bool IsGun() const { return Now >= int32(EWeapon::Pistol); }
	bool IsAiming() const { return bAiming; }
	bool IsForbidden() const { return SayNo > 0.f; } // the player tried where weapons stay in the pocket

	// what to show: the weapon in the hand and the rows of the shop
	FString GetName(bool bItalian) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weapons")
	int32 GetAmmo() const { return Ammo[Now]; }
	void GetOffers(bool bItalian, TArray<FString>& Out) const;

	static constexpr int32 Items = 5;
	static FLinearColor Colour() { return FLinearColor(1.f, 0.42f, 0.12f); }

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UInstancedStaticMeshComponent> Ring;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UInstancedStaticMeshComponent> Holes; // the oldest used again

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UPointLightComponent> Flash;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Tracers;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMesh>> Models; // by weapon, then the vest

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Held;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Vest;

	UPROPERTY()
	TObjectPtr<ACityPeople> People;

	UPROPERTY()
	TObjectPtr<ACityTraffic> Traffic;

	UPROPERTY()
	TObjectPtr<ADeliverySystem> Purse;

	TWeakObjectPtr<AOnFootPlayer> Man;
	int32 Now = 0;
	int32 Ammo[int32(EWeapon::Num)] = {};
	bool bOwned[int32(EWeapon::Num)] = {true, false, false, false};
	bool bHere = false, bAiming = false, bButton = false, bLeftFist = false, bToStrike = false;
	float SinceAttack = 100.f, SayNo = 0.f, FlashLeft = 0.f, NextPoliceShot = 1.f; // seconds
	int32 NextHole = 0, NextTracer = 0;
	TArray<float> TracerLeft;
	FVector2D Place = FVector2D(1e9, 1e9); // far from everything until the data gives one

	AOnFootPlayer* GetMan() const;
	TArray<FVector> Quiet; // where weapons stay in the pocket (gameplay.json of the zone)
	bool IsAllowed(const AOnFootPlayer& Who) const;
	void Dress(AOnFootPlayer& Who);
	void Pose(AOnFootPlayer& Who);
	void Strike(AOnFootPlayer& Who); // the blow lands
	void Shoot(AOnFootPlayer& Who);
	void Meet(const FHitResult& Hit, const FVector& Way, float Damage, float Dent, float Impulse);
	void Trace(const FVector& From, const FVector& To);
	void Police(AOnFootPlayer& Who);
	void Heat(int32 AtLeast);
	void Save() const;
};
