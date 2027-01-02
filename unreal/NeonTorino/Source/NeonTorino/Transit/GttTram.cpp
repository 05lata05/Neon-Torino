#include "GttTram.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "City/CityWeather.h"
#include "Components/PointLightComponent.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Player/DeliverySystem.h"
#include "Player/OnFootPlayer.h"
#include "Components/TextRenderComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/SoftObjectPath.h"

DEFINE_LOG_CATEGORY_STATIC(LogGttTram, Log, All);

namespace
{
	constexpr int32 Ticket = 2; // euros, invented
	constexpr float DoorAt = 100.f; // cm before and behind the middle of modules 1 and 3
	// art/tools/build_tram_inside.py (cm, in the frame of each module's model)
	constexpr float AisleFloor = 35.f, AisleFront = 85.f, AisleBack = -200.f;
	struct FTramSeat
	{
		int32 Module;
		float X, Y, Floor, Yaw, Seat; // Yaw 0: looking forward; the driver first
	};
	const FTramSeat TramSeats[] = {{0, 192.f, 0.f, 50.f, 0.f, 46.f}, {0, -164.f, -87.f, 35.f, 0.f, 47.f}, {0, 16.f, 87.f, 35.f, 0.f, 47.f}, {0, -36.f, -87.f, 35.f, 180.f, 47.f},
		{1, 82.f, -87.f, 35.f, 0.f, 47.f}, {1, 152.f, -87.f, 35.f, 0.f, 47.f}, {2, -64.f, 87.f, 35.f, 0.f, 47.f}, {2, 116.f, -87.f, 35.f, 0.f, 47.f},
		{3, -121.f, -87.f, 35.f, 0.f, 47.f}, {3, 15.f, -87.f, 35.f, 0.f, 47.f}, {3, 151.f, -87.f, 35.f, 0.f, 47.f}, {4, -24.f, 87.f, 35.f, 0.f, 47.f},
		{4, -254.f, 0.f, 35.f, 0.f, 47.f}};
}

float AGttTram::ModuleLength(int32 Index)
{
	// cab module, suspended (doors), middle on bogie, suspended (doors), rear module with the lounge
	static const float Lengths[NumModules] = {700.f, 440.f, 560.f, 440.f, 620.f};
	return Lengths[FMath::Clamp(Index, 0, NumModules - 1)];
}

float AGttTram::TotalLength()
{
	float L = Gap * (NumModules - 1);
	for (int32 i = 0; i < NumModules; ++i)
	{
		L += ModuleLength(i);
	}
	return L;
}

FVector AGttTram::ModuleSizeCm(int32 Index) const
{
	return FVector(ModuleLength(Index), Width, Height);
}

AGttTram::AGttTram()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	RootComponent = Root;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* CubeMesh = Cube.Succeeded() ? Cube.Object : nullptr;

	// a part of a module, sized and placed in metres from the module's centre (x forward, y right, z up),
	// converted to the module's local space (a 100 cm cube scaled to the module's size)
	auto AddPart = [this, CubeMesh](UStaticMeshComponent* Module, const FVector& ModuleM, const FString& Name, FName Tag, FVector SizeM, FVector CentreM)
	{
		UStaticMeshComponent* P = CreateDefaultSubobject<UStaticMeshComponent>(*Name);
		P->SetupAttachment(Module);
		P->SetMobility(EComponentMobility::Movable);
		P->SetStaticMesh(CubeMesh);
		P->SetRelativeScale3D(SizeM / ModuleM);
		P->SetRelativeLocation(CentreM / ModuleM * 100.f);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->ComponentTags.Add(Tag);
		// hidden when the module's art model is in its slot
		P->ComponentTags.Add(TEXT("Placeholder"));
	};

	ModuleMeshes.Init(nullptr, NumModules);

	const float H = Height / 100.f, Half = H / 2, W = Width / 100.f;
	for (int32 i = 0; i < NumModules; ++i)
	{
		const FString N = FString::Printf(TEXT("Module%d"), i);
		UStaticMeshComponent* M = CreateDefaultSubobject<UStaticMeshComponent>(*N);
		M->SetupAttachment(Root);
		M->SetMobility(EComponentMobility::Movable);
		// placed in world space every frame, independently of the actor's root
		M->SetUsingAbsoluteLocation(true);
		M->SetUsingAbsoluteRotation(true);
		M->SetStaticMesh(CubeMesh);
		const float L = ModuleLength(i) / 100.f;
		const FVector Size(L, W, H);
		M->SetRelativeScale3D(Size);
		M->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		M->SetSimulatePhysics(false);
		M->ComponentTags.Add(TEXT("Yellow"));
		Modules.Add(M);

		// blue lower body, dark window band, light grey roof
		AddPart(M, Size, N + TEXT("Lower"), TEXT("Blue"), FVector(L + 0.01f, W + 0.02f, 0.9f), FVector(0, 0, -Half + 0.55f));
		AddPart(M, Size, N + TEXT("Windows"), TEXT("Glass"), FVector(L - 0.4f, W + 0.04f, 1.3f), FVector(0, 0, -Half + 1.75f));
		AddPart(M, Size, N + TEXT("Roof"), TEXT("Roof"), FVector(L - 0.2f, W - 0.2f, 0.15f), FVector(0, 0, Half + 0.07f));
		if (i == 0 || i == 2 || i == NumModules - 1)
		{
			// equipment on the roof above the bogies
			AddPart(M, Size, N + TEXT("RoofBox"), TEXT("Roof"), FVector(FMath::Min(2.5f, L - 1.f), 1.6f, 0.3f), FVector(0, 0, Half + 0.25f));
		}
		if (i == 1 || i == 3)
		{
			// two double doors (1.30 m) per suspended module, on the right side only: single-ended tram; each door
			// is two leaves hinged at its sides, closing towards its centre (boxes until the leaf model exists)
			for (const float X : {-100.f, 100.f})
			{
				for (const float Extent : {1.f, -1.f})
				{
					FDoorLeaf Leaf;
					Leaf.Module = i;
					Leaf.Hinge = FVector(X - Extent * LeafWidth, Width / 2 + 3.f, -Height / 2 + LeafBottom);
					Leaf.Extent = Extent;
					const FString LeafName = FString::Printf(TEXT("%sDoor%s%s"), *N, X < 0 ? TEXT("Rear") : TEXT("Front"),
						Extent > 0 ? TEXT("LeafA") : TEXT("LeafB"));
					UStaticMeshComponent* P = CreateDefaultSubobject<UStaticMeshComponent>(*LeafName);
					P->SetupAttachment(M);
					P->SetMobility(EComponentMobility::Movable);
					P->SetUsingAbsoluteScale(true);
					P->SetStaticMesh(CubeMesh);
					P->SetRelativeScale3D(FVector(LeafWidth, 4.f, LeafHeight) / 100.f);
					P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					P->ComponentTags.Add(TEXT("Door"));
					DoorLeaves.Add(P);
					LeafLayout.Add(Leaf);
				}
			}
		}
	}

	// cab: large windscreen, blue front mask, headlights, destination display
	{
		UStaticMeshComponent* M = Modules[0];
		const float L = ModuleLength(0) / 100.f;
		const FVector Size(L, W, H);
		AddPart(M, Size, TEXT("Windscreen"), TEXT("Glass"), FVector(0.08f, W - 0.1f, 1.7f), FVector(L / 2 + 0.03f, 0, -Half + 2.05f));
		AddPart(M, Size, TEXT("FrontMask"), TEXT("Blue"), FVector(0.1f, W + 0.02f, 1.15f), FVector(L / 2 + 0.04f, 0, -Half + 0.6f));
		AddPart(M, Size, TEXT("Display"), TEXT("Dark"), FVector(0.06f, 1.4f, 0.3f), FVector(L / 2 + 0.05f, 0, Half - 0.22f));
		for (const float Y : {-0.85f, 0.85f})
		{
			AddPart(M, Size, Y < 0 ? TEXT("HeadlightL") : TEXT("HeadlightR"), TEXT("Light"), FVector(0.06f, 0.3f, 0.12f), FVector(L / 2 + 0.1f, Y, -Half + 0.8f));
		}
	}
	// rear: rear window and red lights
	{
		UStaticMeshComponent* M = Modules[NumModules - 1];
		const float L = ModuleLength(NumModules - 1) / 100.f;
		const FVector Size(L, W, H);
		AddPart(M, Size, TEXT("RearWindow"), TEXT("Glass"), FVector(0.06f, W - 0.3f, 1.2f), FVector(-L / 2 - 0.03f, 0, -Half + 1.9f));
		for (const float Y : {-0.85f, 0.85f})
		{
			AddPart(M, Size, Y < 0 ? TEXT("TailLightL") : TEXT("TailLightR"), TEXT("Red"), FVector(0.06f, 0.25f, 0.12f), FVector(-L / 2 - 0.06f, Y, -Half + 0.8f));
		}
	}
	// pantograph on the middle module
	{
		UStaticMeshComponent* M = Modules[2];
		const FVector Size(ModuleLength(2) / 100.f, W, H);
		AddPart(M, Size, TEXT("PantographBase"), TEXT("Dark"), FVector(1.2f, 0.9f, 0.12f), FVector(0, 0, Half + 0.46f));
		AddPart(M, Size, TEXT("PantographArm"), TEXT("Dark"), FVector(0.08f, 0.08f, 1.1f), FVector(0.3f, 0, Half + 1.05f));
		AddPart(M, Size, TEXT("PantographHead"), TEXT("Dark"), FVector(0.15f, 1.6f, 0.06f), FVector(0.3f, 0, Half + 1.6f));
	}
}

void AGttTram::Setup(USplineComponent* InPath, const TArray<float>& InStops, const TArray<FString>& InNames, const FString& InLine, float Start)
{
	Path = InPath;
	Stops = InStops;
	Names = InNames;
	Line = InLine;
	S = FMath::Max(Start, TotalLength() + 100.f);
	Speed = 0.f;
	DoorOpen = 0.f;

	// art models first, so the livery below only paints the boxes still in use
	FindArtMeshes();
	ApplyArtMeshes();

	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (Base)
	{
		TMap<FName, UMaterialInstanceDynamic*> Paints;
		auto Paint = [&](FName Tag, const FLinearColor& C)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
			M->SetVectorParameterValue(TEXT("Color"), C);
			Paints.Add(Tag, M);
		};
		Paint(TEXT("Yellow"), Yellow);
		Paint(TEXT("Blue"), Blue);
		Paint(TEXT("Glass"), FLinearColor(0.02f, 0.035f, 0.05f));
		Paint(TEXT("Door"), FLinearColor(0.05f, 0.07f, 0.09f));
		Paint(TEXT("Roof"), FLinearColor(0.72f, 0.73f, 0.72f));
		Paint(TEXT("Dark"), FLinearColor(0.06f, 0.06f, 0.06f));
		Paint(TEXT("Light"), FLinearColor(1.f, 0.97f, 0.85f));
		Paint(TEXT("Red"), FLinearColor(0.8f, 0.02f, 0.02f));
		TArray<UStaticMeshComponent*> Parts;
		GetComponents<UStaticMeshComponent>(Parts);
		for (UStaticMeshComponent* P : Parts)
		{
			for (const TPair<FName, UMaterialInstanceDynamic*>& Pair : Paints)
			{
				if (P->ComponentHasTag(Pair.Key))
				{
					P->SetMaterial(0, Pair.Value);
					break;
				}
			}
		}
	}

	// line number on the destination display
	if (UStaticMeshComponent* Cab = Modules.Num() ? Modules[0].Get() : nullptr)
	{
		UTextRenderComponent* Number = NewObject<UTextRenderComponent>(this, TEXT("LineNumber"));
		Number->SetupAttachment(Cab);
		Number->SetUsingAbsoluteScale(true);
		Number->RegisterComponent();
		Number->SetTextRenderColor(FColor(255, 170, 30));
		const float L = ModuleLength(0);
		Number->SetRelativeLocation(FVector((L / 2 + 9.f) / L * 100.f, 0.f, (Height / 2 - 22.f) / Height * 100.f));
		if (ModuleMeshes.Num() && ModuleMeshes[0])
		{
			// the model's display lies on the slanted windscreen: 2.74 m forward, 2.59 m up, leaning back by 26 degrees
			Number->SetRelativeLocation(FVector((274.f + 4.f) / L * 100.f, 0.f, (259.f - Height / 2) / Height * 100.f));
			Number->SetRelativeRotation(FRotator(26.f, 0.f, 0.f));
			Number->SetTextRenderColor(FColor(235, 240, 255)); // white LEDs, as on the real trams
		}
		Number->SetText(FText::FromString(Line));
		Number->SetHorizontalAlignment(EHTA_Center);
		Number->SetVerticalAlignment(EVRTA_TextCenter);
		Number->SetWorldSize(24.f);
		Number->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Place();
	UpdateDoors(0.f);
}

void AGttTram::FindArtMeshes()
{
	// every static mesh imported by import_art.py, by asset name (the names are unique by art/ASSETS.md)
	TMap<FName, FSoftObjectPath> Art;
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	FARFilter Filter;
	Filter.PackagePaths.Add(TEXT("/Game/Art"));
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(UStaticMesh::StaticClass()->GetClassPathName());
	// with play.bat (-game) the registry may not have scanned the art folder yet when play starts
	Registry.ScanPathsSynchronous({TEXT("/Game/Art")});
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);
	for (const FAssetData& Asset : Assets)
	{
		Art.Add(Asset.AssetName, Asset.GetSoftObjectPath());
	}
	auto Find = [&Art](FName Name) -> UStaticMesh*
	{
		const FSoftObjectPath* P = Art.Find(Name);
		return P ? Cast<UStaticMesh>(P->TryLoad()) : nullptr;
	};

	ModuleMeshes.SetNum(NumModules);
	TArray<FString> Found;
	for (int32 i = 0; i < NumModules; ++i)
	{
		if (!ModuleMeshes[i])
		{
			ModuleMeshes[i] = Find(*FString::Printf(TEXT("SM_GTT8000_Module%d"), i));
		}
		if (ModuleMeshes[i])
		{
			Found.Add(ModuleMeshes[i]->GetName());
		}
	}
	if (!DoorLeafMesh)
	{
		DoorLeafMesh = Find(TEXT("SM_GTT8000_DoorLeaf"));
	}
	if (DoorLeafMesh)
	{
		Found.Add(DoorLeafMesh->GetName());
	}
	UE_LOG(LogGttTram, Log, TEXT("Tram %s: art models in use: %s"), *Line,
		Found.IsEmpty() ? TEXT("none (placeholders)") : *FString::Join(Found, TEXT(", ")));
}

void AGttTram::ApplyArtMeshes()
{
	for (int32 i = 0; i < Modules.Num() && i < ModuleMeshes.Num(); ++i)
	{
		UStaticMesh* Mesh = ModuleMeshes[i];
		UStaticMeshComponent* Module = Modules[i];
		if (!Mesh || !Module)
		{
			continue;
		}
		// the box stays for the collision, hidden with its painted parts
		Module->SetVisibility(false, false);
		for (USceneComponent* Child : Module->GetAttachChildren())
		{
			if (Child && Child->ComponentHasTag(TEXT("Placeholder")))
			{
				Child->SetVisibility(false, false);
			}
		}
		UStaticMeshComponent* Model = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Module%dModel"), i));
		Model->SetupAttachment(Module);
		Model->SetMobility(EComponentMobility::Movable);
		Model->SetUsingAbsoluteScale(true);
		Model->SetStaticMesh(Mesh);
		Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		// contract pivot: centre of the module at rail-top height (the box's centre is half the height above it)
		Model->SetRelativeLocation(FVector(0.f, 0.f, -50.f));
		Model->RegisterComponent();
		Models.Add(Model);
		// the see-through panes are a mesh of their own (art/tools/build_tram.py)
		const FString Pane = FString::Printf(TEXT("SM_GTT8000_Module%d_Glass"), i);
		if (UStaticMesh* Glass = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Tram/%s.%s"), *Pane, *Pane)))
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetupAttachment(Model);
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Glass);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->RegisterComponent();
			bHasInside = true;
		}
	}

	bDoorLeafModel = DoorLeafMesh != nullptr;
	if (bDoorLeafModel)
	{
		for (int32 k = 0; k < DoorLeaves.Num(); ++k)
		{
			UStaticMeshComponent* P = DoorLeaves[k];
			P->SetStaticMesh(DoorLeafMesh);
			P->ComponentTags.Remove(TEXT("Door")); // keeps its own materials
			// outer face (+X) turned to the right side of the tram; leaf mirrored so it extends towards the door's centre
			P->SetRelativeRotation(FRotator(0.f, 90.f, 0.f));
			const float Mirror = (LeafLayout[k].Extent > 0 ? 1.f : -1.f) * (bFlipDoorLeafModel ? -1.f : 1.f);
			P->SetRelativeScale3D(FVector(1.f, Mirror, 1.f));
		}
	}
}

void AGttTram::UpdateDoors(float DeltaSeconds)
{
	// open only once stopped at a stop, close in the last DoorTime seconds of it
	const bool bOpen = Dwell > DoorTime && Speed < 5.f;
	DoorOpen = FMath::Clamp(DoorOpen + (bOpen ? 1.f : -1.f) * DeltaSeconds / FMath::Max(DoorTime, 0.1f), 0.f, 1.f);
	const float Out = PlugOut * FMath::Clamp(DoorOpen / 0.3f, 0.f, 1.f);
	const float Slide = LeafWidth * FMath::Clamp((DoorOpen - 0.3f) / 0.7f, 0.f, 1.f);

	for (int32 k = 0; k < DoorLeaves.Num(); ++k)
	{
		const FDoorLeaf& Leaf = LeafLayout[k];
		// the model has its pivot at the hinge; the box is centred on the leaf
		FVector Cm = Leaf.Hinge;
		if (!bDoorLeafModel)
		{
			Cm += FVector(Leaf.Extent * LeafWidth / 2, 0.f, LeafHeight / 2);
		}
		// between the two doors of a module two open leaves pass over each other: one further out
		const bool bOver = Leaf.Extent > 0.f && Leaf.Hinge.X > 0.f;
		Cm += FVector(-Leaf.Extent * Slide, bOver ? Out * 1.75f : Out, 0.f);
		// the module is a 100 cm cube scaled to its size: relative locations are in its scaled units
		DoorLeaves[k]->SetRelativeLocation(Cm / ModuleSizeCm(Leaf.Module) * 100.f);
	}
}

void AGttTram::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Path)
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	const float Length = Path->GetSplineLength();

	// target speed: stops, then obstacles (browser game: src/entities/trams.js, updateTrams)
	float Target = TopSpeed;
	if (Dwell > 0.f)
	{
		Dwell -= Dt;
		Target = 0.f;
	}
	else if (DoorOpen > 0.f)
	{
		// leave only with the doors closed
		Target = 0.f;
	}
	else
	{
		const float* Next = Stops.FindByPredicate([this](float Stop) { return Stop > LastStop + 400.f && Stop > S - 60.f; });
		if (Next)
		{
			const float D = *Next - S;
			if (D < 100.f && Speed < 200.f)
			{
				Dwell = FMath::FRandRange(10.f, 15.f);
				LastStop = *Next;
				Target = 0.f;
			}
			else
			{
				Target = FMath::Min(Target, FMath::Sqrt(FMath::Max(0.f, D) * 2.f * ServiceBraking * 0.8f) + 100.f);
			}
		}
	}

	if (Rider.IsValid())
	{
		// gently to the end of the line, with the player on board
		Target = FMath::Min(Target, FMath::Sqrt(FMath::Max(0.f, Length - 180.f - S) * 2.f * ServiceBraking * 0.8f) + 20.f);
	}
	const float Obstacle = ObstacleDistance();
	if (Obstacle < LookAhead)
	{
		// stop about 3 m before it
		Target = FMath::Min(Target, FMath::Max(0.f, (Obstacle - 300.f) * 1.5f));
	}

	if (Speed < Target)
	{
		Speed = FMath::Min(Target, Speed + Acceleration * Dt);
	}
	else
	{
		Speed = FMath::Max(Target, Speed - (Obstacle < 900.f ? EmergencyBraking : ServiceBraking) * Dt);
	}
	S += Speed * Dt;

	// end of the line: start again from its beginning
	if (S > Length - 180.f && Rider.IsValid())
	{
		Speed = 0.f;
		Dwell = DoorTime + 1.f; // it waits until the player is out
	}
	else if (S > Length - 100.f)
	{
		S = TotalLength() + 100.f;
		Speed = 0.f;
		LastStop = -1e9f;
	}
	Place();
	UpdateDoors(Dt);
	CarryRider();

	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	const double Away = Pawn && Modules.Num() ? FVector::Dist2D(Pawn->GetActorLocation(), Modules[NumModules / 2]->GetComponentLocation()) : 1e9;
	if (bHasInside && Away < 9000.0)
	{
		Inhabit();
	}
	else if (Away > 14000.0 && Seats.Num())
	{
		Empty();
	}
}

void AGttTram::Inhabit()
{
	if (Seats.Num() < UE_ARRAY_COUNT(TramSeats)) // one a frame
	{
		const FTramSeat& Seat = TramSeats[Seats.Num()];
		USceneComponent* C = NewObject<USceneComponent>(this);
		C->SetupAttachment(Models[Seat.Module]);
		C->SetMobility(EComponentMobility::Movable);
		C->SetRelativeLocationAndRotation(FVector(Seat.X, Seat.Y, Seat.Floor), FRotator(0.f, Seat.Yaw, 0.f));
		C->RegisterComponent();
		const bool bDriver = Seats.Num() == 0;
		Seats.Add(C);
		FWalkingBody& Person = Aboard.AddDefaulted_GetRef();
		if ((bDriver || FMath::FRand() < 0.6f) && Person.Build(this, C, FMath::RandRange(0, FWalkingBody::NumLooks - 1), 0.f, FMath::RandRange(0, 7)))
		{
			Person.Sit(Seat.Seat, 4.f);
			for (const int32 Hand : {FWalkingBody::RightArm, FWalkingBody::LeftArm})
			{
				Person.Reach(Hand, bDriver ? 42.f : 34.f, bDriver ? 34.f : 40.f);
			}
			TArray<USceneComponent*> Parts;
			C->GetChildrenComponents(true, Parts);
			for (USceneComponent* Part : Parts)
			{
				if (UStaticMeshComponent* Piece = Cast<UStaticMeshComponent>(Part))
				{
					Piece->SetCastShadow(false);
					Piece->SetCullDistance(6000.f);
				}
			}
		}
	}
	else if (Lamps.IsEmpty())
	{
		for (int32 i = 0; i < Models.Num(); ++i)
		{
			UPointLightComponent* Lamp = NewObject<UPointLightComponent>(this);
			Lamp->SetupAttachment(Models[i]);
			Lamp->SetMobility(EComponentMobility::Movable);
			Lamp->SetIntensityUnits(ELightUnits::Candelas);
			Lamp->SetLightColor(FLinearColor(1.f, 0.96f, 0.9f));
			Lamp->SetAttenuationRadius(450.f);
			Lamp->SetCastShadows(false);
			Lamp->SetRelativeLocation(FVector(0.f, 0.f, 215.f));
			Lamp->SetIntensity(0.f);
			Lamp->RegisterComponent();
			Lamps.Add(Lamp);
		}
	}
	const TActorIterator<ACityWeather> Weather(GetWorld());
	const float Dark = Weather ? Weather->GetNight() : 0.f;
	for (UPointLightComponent* Lamp : Lamps)
	{
		Lamp->SetIntensity(5.f * Dark);
		Lamp->SetVisibility(Dark > 0.05f);
	}
}

void AGttTram::Empty()
{
	for (USceneComponent* Seat : Seats)
	{
		TArray<USceneComponent*> Parts;
		Seat->GetChildrenComponents(true, Parts);
		for (USceneComponent* Part : Parts)
		{
			Part->DestroyComponent();
		}
		Seat->DestroyComponent();
	}
	for (UPointLightComponent* Lamp : Lamps)
	{
		Lamp->DestroyComponent();
	}
	Seats.Reset();
	Aboard.Reset();
	Lamps.Reset();
}

FVector AGttTram::FindOpenDoor(const FVector& Near) const
{
	FVector Best = FVector::ZeroVector;
	if (!bHasInside || DoorOpen < 0.7f)
	{
		return Best;
	}
	for (const int32 Module : {1, 3})
	{
		for (const float X : {-DoorAt, DoorAt})
		{
			const FVector At = Models[Module]->GetComponentTransform().TransformPositionNoScale(FVector(X, Width / 2 + 60.f, 0.f));
			if (Best.IsZero() || FVector::DistSquared(At, Near) < FVector::DistSquared(Best, Near))
			{
				Best = At;
			}
		}
	}
	return Best;
}

bool AGttTram::OpenDoor(const FVector& Near, FVector& At, FVector& In) const
{
	const FVector Door = Dwell > DoorTime + 1.f ? FindOpenDoor(Near) : FVector::ZeroVector;
	if (Door.IsZero())
	{
		return false;
	}
	At = Door;
	double Least = 1e12;
	for (const UStaticMeshComponent* Module : Models)
	{
		if (const double Away = FVector::DistSquared2D(Module->GetComponentLocation(), Door); Away < Least)
		{
			Least = Away;
			In = -Module->GetRightVector();
		}
	}
	return true;
}

bool AGttTram::Comes(const FVector2D& Zebra, float Half) const
{
	for (const UStaticMeshComponent* Module : Modules)
	{
		if (FVector2D::Distance(FVector2D(Module->GetComponentLocation()), Zebra) < 560.0)
		{
			return true; // over it
		}
	}
	const FVector2D Dir = FVector2D(Modules[0]->GetForwardVector()).GetSafeNormal(), To = Zebra - FVector2D(Modules[0]->GetComponentLocation());
	const double Ahead = FVector2D::DotProduct(To, Dir) - ModuleLength(0) / 2;
	return Speed > 40.f && Ahead > 0.0 && Ahead < 400.0 + Speed * 3.0 && FMath::Abs(To.X * Dir.Y - To.Y * Dir.X) < Half + 200.0;
}

void AGttTram::Stand(AOnFootPlayer& Person, int32 Module, float X)
{
	// through the bellows one comes into the next module
	RiderIn = Module;
	const float Half = ModuleLength(Module) / 2 + Gap / 2 + 1.f;
	Person.Board(Models[Module], FVector(X, 0.f, AisleFloor), Module == NumModules - 1 ? AisleBack : -Half, Module == 0 ? AisleFront : Half);
}

void AGttTram::CarryRider()
{
	AOnFootPlayer* Person = Rider.Get();
	if (!Person || !Person->IsRiding())
	{
		Rider = nullptr;
		return;
	}
	const float X = float(Person->GetPlace().X), Half = (ModuleLength(RiderIn) + Gap) / 2;
	if (X > Half && RiderIn > 0)
	{
		Stand(*Person, RiderIn - 1, X - Half - (ModuleLength(RiderIn - 1) + Gap) / 2);
	}
	else if (X < -Half && RiderIn < NumModules - 1)
	{
		Stand(*Person, RiderIn + 1, X + Half + (ModuleLength(RiderIn + 1) + Gap) / 2);
	}
}

bool AGttTram::Board(AOnFootPlayer* Person)
{
	const FVector At = Person->GetActorLocation(), Door = FindOpenDoor(At);
	if (Door.IsZero() || Person->HasFainted() || FVector::Dist2D(Door, At) > 190.0 || FMath::Abs(Door.Z - At.Z) > 250.0)
	{
		return false;
	}
	for (const int32 Module : {1, 3})
	{
		const float X = float(Models[Module]->GetComponentTransform().InverseTransformPositionNoScale(Door).X);
		if (FMath::Abs(FMath::Abs(X) - DoorAt) < 5.f)
		{
			Rider = Person;
			Stand(*Person, Module, X);
			if (const TActorIterator<ADeliverySystem> Purse(GetWorld()); Purse)
			{
				Purse->Pay(Ticket);
			}
			return true;
		}
	}
	return false;
}

bool AGttTram::Alight(AOnFootPlayer* Person)
{
	if (Rider != Person || DoorOpen < 0.7f)
	{
		return false;
	}
	const FVector Door = FindOpenDoor(Person->GetActorLocation());
	Rider = nullptr;
	Person->Alight(Door + FVector(0.0, 0.0, 105.0), float(Models[RiderIn]->GetComponentRotation().Yaw) + 90.f);
	return true;
}

FString AGttTram::StopName() const
{
	const bool bHere = Dwell > 0.f || DoorOpen > 0.f;
	for (int32 i = 0; i < Stops.Num() && i < Names.Num(); ++i)
	{
		if (bHere ? FMath::Abs(Stops[i] - LastStop) < 1.f : Stops[i] > LastStop + 400.f && Stops[i] > S - 60.f)
		{
			return Names[i];
		}
	}
	return FString();
}

FString AGttTram::GetWords(const AOnFootPlayer& Person, bool bItalian) const
{
	const FString Stop = StopName();
	if (Rider == &Person)
	{
		const bool bHere = Dwell > 0.f || DoorOpen > 0.f;
		FString Words = TEXT("Tram ") + Line;
		if (Stop.IsEmpty())
		{
			Words += bItalian ? TEXT("  |  Capolinea") : TEXT("  |  End of the line");
		}
		else
		{
			Words += bHere ? (bItalian ? TEXT("  |  Fermata: ") : TEXT("  |  Stop: ")) : (bItalian ? TEXT("  |  Prossima fermata: ") : TEXT("  |  Next stop: "));
			Words += Stop;
		}
		return DoorOpen >= 0.7f ? Words + (bItalian ? TEXT("  |  E: scendi") : TEXT("  |  E: get off")) : Words;
	}
	const FVector At = Person.GetActorLocation(), Door = Person.IsRiding() ? FVector::ZeroVector : FindOpenDoor(At);
	if (Door.IsZero() || FVector::Dist2D(Door, At) > 190.0)
	{
		return FString();
	}
	return (bItalian ? TEXT("E: sali sul tram ") : TEXT("E: take tram ")) + Line + FString::Printf(TEXT(" (%d \u20AC)"), Ticket);
}

float AGttTram::ObstacleDistance() const
{
	const FVector Ahead = Path->GetLocationAtDistanceAlongSpline(S, ESplineCoordinateSpace::World);
	const FVector Dir = Path->GetDirectionAtDistanceAlongSpline(S, ESplineCoordinateSpace::World).GetSafeNormal2D();
	const FVector Start = Ahead + Dir * 100.f + FVector(0, 0, FloorHeight + Height / 2);
	const FVector End = Start + Dir * LookAhead;

	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_Vehicle);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GttTramAhead), false, this);

	FHitResult Hit;
	const FCollisionShape Box = FCollisionShape::MakeBox(FVector(50.f, Width / 2 + 10.f, Height / 2 - 20.f));
	if (GetWorld()->SweepSingleByObjectType(Hit, Start, End, Dir.ToOrientationQuat(), Objects, Box, Params))
	{
		return Hit.Distance + 100.f;
	}
	return TNumericLimits<float>::Max();
}

void AGttTram::Place()
{
	// the root follows the front (for the camera, sound, debugging); the modules use absolute transforms
	SetActorLocation(Path->GetLocationAtDistanceAlongSpline(S, ESplineCoordinateSpace::World), false, nullptr, ETeleportType::None);
	float D = S;
	for (int32 i = 0; i < Modules.Num(); ++i)
	{
		const float L = ModuleLength(i);
		PlaceModule(Modules[i], D, L);
		D -= L + Gap;
	}
}

void AGttTram::PlaceModule(UStaticMeshComponent* Module, float FrontDistance, float Length)
{
	// each module sits on the chord between its two ends, so the tram bends on curves
	const FVector A = Path->GetLocationAtDistanceAlongSpline(FMath::Max(0.f, FrontDistance), ESplineCoordinateSpace::World);
	const FVector B = Path->GetLocationAtDistanceAlongSpline(FMath::Max(0.f, FrontDistance - Length), ESplineCoordinateSpace::World);
	const FVector Mid = (A + B) / 2 + FVector(0, 0, FloorHeight + Height / 2);
	const FRotator Rot = (A - B).IsNearlyZero() ? Module->GetComponentRotation() : (A - B).GetSafeNormal2D().Rotation();
	Module->SetWorldLocationAndRotation(Mid, Rot, false, nullptr, ETeleportType::None);
}
