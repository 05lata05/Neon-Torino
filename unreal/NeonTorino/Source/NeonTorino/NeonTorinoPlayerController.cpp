// Copyright Epic Games, Inc. All Rights Reserved.


#include "NeonTorinoPlayerController.h"
#include "City/CityData.h"
#include "City/CityPeople.h"
#include "City/CityGroups.h"
#include "City/RoomPeople.h"
#include "NeonTorinoPawn.h"
#include "Player/CarHandling.h"
#include "NeonTorinoUI.h"
#include "EnhancedInputSubsystems.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Blueprint/UserWidget.h"
#include "NeonTorino.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerStart.h"
#include "Widgets/Input/SVirtualJoystick.h"
#include "City/CityAudio.h"
#include "City/CityWeather.h"
#include "City/StreetScene.h"
#include "City/CitySystems.h"
#include "EngineUtils.h"
#include "InputCoreTypes.h"
#include "Player/CarGarage.h"
#include "Player/CarSkin.h"
#include "Player/OnFootPlayer.h"
#include "City/ShopInteriors.h"
#include "Player/CityActivities.h"
#include "Player/PropertySystem.h"
#include "Player/Racket.h"
#include "Player/Weaponry.h"
#include "Player/StreetHud.h"
#include "Transit/CarModels.h"
#include "Transit/CityTraffic.h"
#include "Transit/TramNetwork.h"

void ANeonTorinoPlayerController::BeginPlay()
{
	Super::BeginPlay();
	
	// ensure we're attached to the vehicle pawn so that World Partition streaming works correctly
	bAttachToPawn = true;

	if (IsLocalPlayerController() && FCityData::IsCity(GetWorld()))
	{
		ClientSetHUD(AStreetHud::StaticClass()); // map, street name, what E does
		bShouldPerformFullTickWhenPaused = true; // the menu reads the keys while the game stands still
		Menu.Begin(this);
	}
}

void ANeonTorinoPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	
	// only add IMCs for local player controllers
	if (IsLocalPlayerController())
	{
		// Add Input Mapping Contexts
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		{
			for (UInputMappingContext* CurrentContext : DefaultMappingContexts)
			{
				Subsystem->AddMappingContext(CurrentContext, 0);
			}

			// only add these IMCs if we're not using mobile touch input
			if (!ShouldUseTouchControls())
			{
				for (UInputMappingContext* CurrentContext : MobileExcludedMappingContexts)
				{
					Subsystem->AddMappingContext(CurrentContext, 0);
				}
			}

			if (bUseSteeringWheelControls)
			{
				Subsystem->AddMappingContext(SteeringWheelInputMappingContext, 0);
			}
		}
	}

	// only spawn UI on local player controllers
	if (IsLocalPlayerController())
	{
		if (ShouldUseTouchControls())
		{
			// spawn the mobile controls widget
			MobileControlsWidget = CreateWidget<UUserWidget>(this, MobileControlsWidgetClass);

			if (MobileControlsWidget)
			{
				// add the controls to the player screen
				MobileControlsWidget->AddToPlayerScreen(0);

			} else {

				UE_LOG(LogNeonTorino, Error, TEXT("Could not spawn mobile controls widget."));

			}
		}
		

		// spawn the UI widget and add it to the viewport
		VehicleUI = CreateWidget<UNeonTorinoUI>(this, VehicleUIClass);

		if (VehicleUI)
		{
			VehicleUI->AddToPlayerScreen(0);

		} else {

			UE_LOG(LogNeonTorino, Error, TEXT("Could not spawn vehicle UI widget."));

		}
	}
}

void ANeonTorinoPlayerController::Tick(float Delta)
{
	Super::Tick(Delta);

	if (Cast<AStreetHud>(GetHUD()))
	{
		const bool bMenu = Menu.Keys(this);
		if (IsValid(VehicleUI))
		{
			VehicleUI->SetVisibility(ESlateVisibility::Hidden); // Player/StreetHud draws our speedometer
		}
		if (bMenu)
		{
			return;
		}
	}
	AwakeFor = FMath::Max(0.f, AwakeFor - Delta);
	if (const AOnFootPlayer* Person = Cast<AOnFootPlayer>(GetPawn()); Person && Person->HasFainted())
	{
		return;
	}
	if (AWeaponry* const Weapons = FindSystem<AWeaponry>(GetWorld()))
	{
		Weapons->Keys(this);
	}
	static const FKey Numbers[ACarGarage::Places] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six};
	for (int32 k = 0; k < ACarGarage::Places; ++k)
	{
		if (WasInputKeyJustPressed(Numbers[k]))
		{
			TakeCarOut(k);
		}
	}
	if (WasInputKeyJustPressed(EKeys::B) && !PutCarAway())
	{
		if (ARacket* const Racket = FindSystem<ARacket>(GetWorld()); Racket && Racket->Pay())
		{
		}
		else if (APropertySystem* const Properties = FindSystem<APropertySystem>(GetWorld()))
		{
			Properties->Buy();
		}
	}
	if (WasInputKeyJustPressed(EKeys::F))
	{
		ACityActivities* const Activities = FindSystem<ACityActivities>(GetWorld());
		if (!Activities || !Activities->Press())
		{
			if (AShopInteriors* const Shops = FindSystem<AShopInteriors>(GetWorld()))
			{
				Shops->Press();
			}
		}
	}
	if (WasInputKeyJustPressed(EKeys::G))
	{
		ACityPeople* const Someone = FindSystem<ACityPeople>(GetWorld());
		if (!Someone || !Someone->Talk())
		{
			ACityGroups* const Group = FindSystem<ACityGroups>(GetWorld());
			ARoomPeople* const Seated = FindSystem<ARoomPeople>(GetWorld());
			if ((!Group || !Group->Talk()) && Seated)
			{
				Seated->Talk();
			}
		}
	}
	if (WasInputKeyJustPressed(EKeys::N))
	{
		if (ACityWeather* const Days = FindSystem<ACityWeather>(GetWorld()))
		{
			Days->SetDay(Days->GetDayIndex() + (IsInputKeyDown(EKeys::LeftShift) ? 30 : 1)); // tomorrow, or a month on
		}
	}
	if (WasInputKeyJustPressed(EKeys::E))
	{
		UseVehicle();
	}
	if (ACityAudio* const Audio = FindSystem<ACityAudio>(GetWorld()))
	{
		if (WasInputKeyJustPressed(EKeys::R) && GetPawn() && GetPawn() == VehiclePawn)
		{
			Audio->NextRadio();
		}
		if (WasInputKeyJustPressed(EKeys::V))
		{
			Audio->ToggleSound();
		}
	}
	if (ACityWeather* const Weather = FindSystem<ACityWeather>(GetWorld()))
	{
		if (WasInputKeyJustPressed(EKeys::T))
		{
			Weather->SetHour(Weather->GetHour() + 1.f);
		}
		if (WasInputKeyJustPressed(EKeys::P))
		{
			Weather->SetRain(!Weather->IsRaining());
		}
	}

	if (IsValid(VehiclePawn) && IsValid(VehicleUI) && GetPawn() == VehiclePawn)
	{
		VehicleUI->UpdateSpeed(VehiclePawn->GetChaosVehicleMovement()->GetForwardSpeed());
		VehicleUI->UpdateGear(VehiclePawn->GetChaosVehicleMovement()->GetCurrentGear());
	}
}

void ANeonTorinoPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);

	// get a pointer to the controlled pawn
	ANeonTorinoPawn* Vehicle = Cast<ANeonTorinoPawn>(InPawn);
	if (IsValid(VehicleUI))
	{
		VehicleUI->SetVisibility(ESlateVisibility::Hidden); // the template's speedometer is in miles: Player/StreetHud draws ours
	}
	if (!Vehicle)
	{
		return; // on foot
	}
	VehiclePawn = Vehicle;

	// subscribe to the pawn's OnDestroyed delegate
	VehiclePawn->OnDestroyed.AddUniqueDynamic(this, &ANeonTorinoPlayerController::OnPawnDestroyed);
}

ANeonTorinoPawn* ANeonTorinoPlayerController::SpawnCityCar(const FTransform& Place, int32 Model, UMaterialInterface* Paint)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FTransform At(FRotator(0.f, Place.Rotator().Yaw, 0.f), Place.GetLocation() + FVector(0.f, 0.f, 30.f)); // drops onto its wheels
	ANeonTorinoPawn* Vehicle = GetWorld()->SpawnActor<ANeonTorinoPawn>(VehiclePawnClass, At, Params);
	if (Vehicle && Model != INDEX_NONE) // INDEX_NONE: the car the game starts with
	{
		UCarSkin* Skin = NewObject<UCarSkin>(Vehicle);
		Skin->RegisterComponent();
		Skin->Wear(Model, Paint);
		if (UCarHandling* Handling = Vehicle->GetHandling())
		{
			Handling->Be(Model);
		}
	}
	return Vehicle;
}

bool ANeonTorinoPlayerController::PutCarAway()
{
	ACarGarage* const Garage = FindSystem<ACarGarage>(GetWorld());
	ANeonTorinoPawn* Vehicle = Cast<ANeonTorinoPawn>(GetPawn());
	if (!Garage || !Garage->IsHere() || !Vehicle)
	{
		return false;
	}
	if (!Garage->IsFull())
	{
		UseVehicle();
		if (GetPawn() != Vehicle) // out of it: it was standing still
		{
			Garage->PutAway(*Vehicle);
			LeftVehicles.Remove(Vehicle);
			Vehicle->Destroy();
		}
	}
	return true;
}

void ANeonTorinoPlayerController::TakeCarOut(int32 Index)
{
	ACarGarage* const Garage = FindSystem<ACarGarage>(GetWorld());
	APawn* Person = GetPawn();
	if (!Garage || !Garage->IsHere() || !Garage->GetCars().IsValidIndex(Index) || !Person || Cast<ANeonTorinoPawn>(Person))
	{
		return;
	}
	const FGarageCar Car = Garage->GetCars()[Index];
	if (ANeonTorinoPawn* Vehicle = SpawnCityCar(Garage->GetWayOut(), Car.Model, Car.Paint.IsEmpty() ? nullptr : LoadObject<UMaterialInterface>(nullptr, *Car.Paint)))
	{
		if (UCarHandling* Handling = Vehicle->GetHandling())
		{
			Handling->SetHealth(Car.Health);
		}
		Garage->TakenOut(Index);
		Possess(Vehicle);
		Person->Destroy();
	}
}

void ANeonTorinoPlayerController::TakenAway(const FVector& To, const FVector& Way)
{
	if (ANeonTorinoPawn* Vehicle = Cast<ANeonTorinoPawn>(GetPawn()))
	{
		UseVehicle();
	}
	AOnFootPlayer* Person = Cast<AOnFootPlayer>(GetPawn());
	if (!Person)
	{
		return; // no room to get out: the fine is enough
	}
	Person->SetActorLocation(To + FVector(0.f, 0.f, 100.f), false, nullptr, ETeleportType::TeleportPhysics);
	Person->SetActorRotation(Way.Rotation());
	SetControlRotation(Way.Rotation());
	if (PlayerCameraManager)
	{
		PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black);
	}
}

void ANeonTorinoPlayerController::UseVehicle()
{
	APawn* Current = GetPawn();
	if (!Current)
	{
		return;
	}
	if (ANeonTorinoPawn* Vehicle = Cast<ANeonTorinoPawn>(Current))
	{
		if (Vehicle->GetVelocity().Size() > 350.f)
		{
			return; // not while it moves
		}
		// out of the left door, or of the right one if there is something in the way
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
		const FRotator Face(0.f, Vehicle->GetActorRotation().Yaw, 0.f);
		const FVector Side = FRotationMatrix(Face).GetUnitAxis(EAxis::Y);
		AOnFootPlayer* Person = nullptr;
		for (const float Way : {-170.f, 170.f})
		{
			Person = GetWorld()->SpawnActor<AOnFootPlayer>(AOnFootPlayer::StaticClass(), Vehicle->GetActorLocation() + Side * Way + FVector(0.f, 0.f, 100.f), Face, Params);
			if (Person)
			{
				break;
			}
		}
		if (!Person)
		{
			return;
		}
		Vehicle->DoThrottle(0.f);
		Vehicle->DoSteering(0.f);
		Vehicle->DoHandbrakeStart();
		Vehicle->OnDestroyed.RemoveDynamic(this, &ANeonTorinoPlayerController::OnPawnDestroyed); // losing it no longer respawns the player
		LeftVehicles.Remove(nullptr);
		LeftVehicles.AddUnique(Vehicle);
		if (LeftVehicles.Num() > 4)
		{
			ANeonTorinoPawn* Oldest = LeftVehicles[0];
			LeftVehicles.RemoveAt(0);
			if (Oldest && Oldest != Vehicle)
			{
				Oldest->Destroy();
			}
		}
		Possess(Person);
		SetControlRotation(Face);
		return;
	}

	// a bus or a tram: in and out of its open doors
	if (AOnFootPlayer* Person = Cast<AOnFootPlayer>(Current))
	{
		ACityTraffic* const Buses = FindSystem<ACityTraffic>(GetWorld());
		if (Buses && (Person->IsRiding() ? Buses->Alight(Person) : Buses->Board(Person)))
		{
			return;
		}
		ATramNetwork* const Trams = FindSystem<ATramNetwork>(GetWorld());
		if (Trams && (Person->IsRiding() ? Trams->Alight(Person) : Trams->Board(Person)))
		{
			return;
		}
		if (Person->IsRiding())
		{
			return; // the doors are shut
		}
	}

	// on foot: first a vehicle already there, then the traffic, then the parked cars
	const FVector At = Current->GetActorLocation();
	constexpr float Reach = 380.f;
	ANeonTorinoPawn* Target = nullptr;
	double Nearest = Reach;
	for (TActorIterator<ANeonTorinoPawn> It(GetWorld()); It; ++It)
	{
		const double D = FVector::Dist2D(It->GetActorLocation(), At);
		if (D < Nearest && FMath::Abs(It->GetActorLocation().Z - At.Z) < 200.0) // not through the roof of a garage
		{
			Nearest = D;
			Target = *It;
		}
	}
	if (!Target)
	{
		FTransform Place;
		UMaterialInterface* Paint = nullptr;
		int32 Model = INDEX_NONE;
		ACityTraffic* const Traffic = FindSystem<ACityTraffic>(GetWorld());
		AStreetScene* const Scene = FindSystem<AStreetScene>(GetWorld());
		FString Name;
		if (Traffic && Traffic->TakeCar(At, Reach, Place, Model, Paint))
		{
			Target = SpawnCityCar(Place, Model, Paint);
		}
		else if (Scene && Scene->TakeCar(At, Reach, Place, Name, Paint))
		{
			Target = SpawnCityCar(Place, CarModels::ByName(Name), Paint);
		}
	}
	if (Target)
	{
		Target->DoHandbrakeStop();
		LeftVehicles.Remove(Target);
		Possess(Target);
		Current->Destroy();
	}
}

void ANeonTorinoPlayerController::OnPawnDestroyed(AActor* DestroyedPawn)
{
	if (GetPawn() && GetPawn() != DestroyedPawn)
	{
		return; // a car left behind: the player is somebody else by now
	}
	// find the player start
	TArray<AActor*> ActorList;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), APlayerStart::StaticClass(), ActorList);

	if (ActorList.Num() > 0)
	{
		// spawn a vehicle at the player start
		const FTransform SpawnTransform = ActorList[0]->GetActorTransform();

		if (ANeonTorinoPawn* RespawnedVehicle = GetWorld()->SpawnActor<ANeonTorinoPawn>(VehiclePawnClass, SpawnTransform))
		{
			// possess the vehicle
			Possess(RespawnedVehicle);
		}
	}
}

bool ANeonTorinoPlayerController::ShouldUseTouchControls() const
{
	// are we on a mobile platform? Should we force touch?
	return SVirtualJoystick::ShouldDisplayTouchInterface() || bForceTouchControls;
}
