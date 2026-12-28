// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "Player/GameMenu.h"
#include "NeonTorinoPlayerController.generated.h"

class UInputMappingContext;
class ANeonTorinoPawn;
class UNeonTorinoUI;

/**
 *  Vehicle Player Controller class
 *  Handles input mapping and user interface
 */
UCLASS(abstract, Config="Game")
class ANeonTorinoPlayerController : public APlayerController
{
	GENERATED_BODY()

protected:

	/** Input Mapping Contexts */
	UPROPERTY(EditAnywhere, Category ="Input|Input Mappings")
	TArray<UInputMappingContext*> DefaultMappingContexts;

	/** Input Mapping Contexts */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<UInputMappingContext*> MobileExcludedMappingContexts;

	/** Mobile controls widget to spawn */
	UPROPERTY(EditAnywhere, Category="Input|Touch Controls")
	TSubclassOf<UUserWidget> MobileControlsWidgetClass;

	/** Pointer to the mobile controls widget */
	UPROPERTY()
	TObjectPtr<UUserWidget> MobileControlsWidget;

	/** If true, the player will use UMG touch controls even if not playing on mobile platforms */
	UPROPERTY(EditAnywhere, Config, Category = "Input|Touch Controls")
	bool bForceTouchControls = false;

	/** If true, the optional steering wheel input mapping context will be registered */
	UPROPERTY(EditAnywhere, Category = "Input|Steering Wheel Controls")
	bool bUseSteeringWheelControls = false;

	/** Optional Input Mapping Context to be used for steering wheel input.
	 *  This is added alongside the default Input Mapping Context and does not block other forms of input.
	 */
	UPROPERTY(EditAnywhere, Category = "Input|Steering Wheel Controls", meta = (EditCondition = "bUseSteeringWheelControls"))
	UInputMappingContext* SteeringWheelInputMappingContext;

	/** Type of vehicle to automatically respawn when it's destroyed */
	UPROPERTY(EditAnywhere, Category="Vehicle|Respawn")
	TSubclassOf<ANeonTorinoPawn> VehiclePawnClass;

	/** Pointer to the controlled vehicle pawn */
	TObjectPtr<ANeonTorinoPawn> VehiclePawn;

	/** Type of the UI to spawn */
	UPROPERTY(EditAnywhere, Category="Vehicle|UI")
	TSubclassOf<UNeonTorinoUI> VehicleUIClass;

	/** Pointer to the UI widget */
	UPROPERTY()
	TObjectPtr<UNeonTorinoUI> VehicleUI;
		
protected:

	/** Gameplay initialization */
	virtual void BeginPlay() override;

	/** Input setup */
	virtual void SetupInputComponent() override;

public:

	/** Update vehicle UI on tick */
	virtual void Tick(float Delta) override;

	/** Esc: keys, sound, picture, language (Player/GameMenu) */
	const FGameMenu& GetMenu() const { return Menu; }

	float Health = 100.f; // of the player: outlives the pawn (Player/OnFootPlayer)
	UPROPERTY(BlueprintReadWrite, Category = "Neon Torino|On foot")
	float Armour = 0.f;   // 0-100, the vest (Player/Weaponry)
	float AwakeFor = 0.f; // seconds left to say where the player woke up
	FString AwakeAt;      // where; empty: in front of the Santuario
	// after an arrest: out of the car and into the station
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|On foot")
	void TakenAway(const FVector& To, const FVector& Way);

private:
	FGameMenu Menu;

protected:

	/** Pawn setup */
	virtual void OnPossess(APawn* InPawn) override;

	/** E: gets out of the vehicle, or into the nearest one (own, parked or in the traffic) */
	void UseVehicle();

	/** B on the garage's disc: the car is put away, the player is left on foot. False: not there, or not in a car */
	bool PutCarAway();

	/** A number key on the garage's disc, on foot: drives that car out */
	void TakeCarOut(int32 Index);

	/** Puts a vehicle dressed as a city car at a place of the street; null if there is no room */
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Car")
	ANeonTorinoPawn* SpawnCityCar(const FTransform& Place, int32 Model, class UMaterialInterface* Paint);

	/** Vehicles left on the street by the player, oldest first: only the last few are kept */
	UPROPERTY()
	TArray<TObjectPtr<ANeonTorinoPawn>> LeftVehicles;

	/** Handles pawn destruction and respawning */
	UFUNCTION()
	void OnPawnDestroyed(AActor* DestroyedPawn);

	/** Returns true if the player should use UMG touch controls */
	bool ShouldUseTouchControls() const;
};
