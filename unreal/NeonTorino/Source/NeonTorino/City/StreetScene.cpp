#include "StreetScene.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "CityWeather.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Math/RandomStream.h"

DEFINE_LOG_CATEGORY_STATIC(LogStreetScene, Log, All);

namespace
{
	// heights of tools/export_gltf.mjs (cm). Not measured with a trace: World Partition has not loaded the far streets yet
	constexpr float RoadZ = 8.f, SidewalkZ = 5.f;
	constexpr int32 NumRoomLights = 14;
	constexpr float KerbZ = 6.5f; // parked cars: many have two wheels on the sidewalk
}

AStreetScene::AStreetScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void AStreetScene::ListArt(UClass* Class, TMap<FName, FSoftObjectPath>& Out)
{
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	FARFilter Filter;
	Filter.PackagePaths.Add(TEXT("/Game/Art"));
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(Class->GetClassPathName());
	// with play.bat (-game) the registry may not have scanned the art folder yet when play starts
	Registry.ScanPathsSynchronous({TEXT("/Game/Art")});
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);
	for (const FAssetData& Asset : Assets)
	{
		Out.Add(Asset.AssetName, Asset.GetSoftObjectPath());
	}
}

UHierarchicalInstancedStaticMeshComponent* AStreetScene::MakeInstances(UStaticMesh* Mesh, bool bCollision, float CullDistance)
{
	UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
	C->SetupAttachment(Root);
	C->SetStaticMesh(Mesh);
	C->SetCollisionProfileName(bCollision ? TEXT("BlockAll") : TEXT("NoCollision"));
	C->SetCollisionObjectType(ECC_WorldStatic);
	if (CullDistance > 0)
	{
		C->SetCullDistances(int32(CullDistance * 0.8f), int32(CullDistance));
	}
	C->RegisterComponent();
	return C;
}

void AStreetScene::BeginPlay()
{
	Super::BeginPlay();
	// the axis mapping is found from the gameplay data (its road graph against the imported ground), then reused
	FSantaRitaData Gameplay;
	if (!Gameplay.Load(GetWorld(), DataFile, AxisMode) || !Data.Load(GetWorld(), ScatterFile, Gameplay.AxisMode))
	{
		return;
	}
	const TSharedPtr<FJsonObject>* Models = nullptr;
	if (!Data.Root->TryGetObjectField(TEXT("instances"), Models))
	{
		UE_LOG(LogStreetScene, Warning, TEXT("Street scene: no instances in %s"), *ScatterFile);
		return;
	}
	TMap<FName, FSoftObjectPath> Meshes, Paints;
	ListArt(UStaticMesh::StaticClass(), Meshes);
	ListArt(UMaterialInstanceConstant::StaticClass(), Paints);

	struct FBatch
	{
		FString Model;
		UStaticMesh* Mesh = nullptr;
		UMaterialInterface* Paint = nullptr;
		bool bCar = false;
		bool bTree = false;
		bool bFlat = false; // lines painted on the road
		bool bRoom = false; // furniture: what is solid of it is in the model of the building
		TArray<FTransform> At;
	};
	TArray<FBatch> Batches;
	FRandomStream Random(1982);
	TArray<FString> Missing;
	int32 Count = 0;
	for (const auto& Entry : (*Models)->Values) // auto: the type of the key is not the same in every Unreal version
	{
		const FString Key(*Entry.Key);
		FString Model = Key, Paint;
		Key.Split(TEXT("|"), &Model, &Paint);
		const FSoftObjectPath* MeshPath = Meshes.Find(FName(*Model));
		FBatch Batch;
		Batch.Mesh = MeshPath ? Cast<UStaticMesh>(MeshPath->TryLoad()) : nullptr;
		if (!Batch.Mesh)
		{
			Missing.AddUnique(Model);
			continue;
		}
		if (!Paint.IsEmpty())
		{
			const FSoftObjectPath* PaintPath = Paints.Find(FName(*(TEXT("MI_") + Paint + TEXT("_Car")))); // varnished (import_art.py)
			PaintPath = PaintPath ? PaintPath : Paints.Find(FName(*(TEXT("MI_") + Paint)));
			Batch.Paint = PaintPath ? Cast<UMaterialInterface>(PaintPath->TryLoad()) : nullptr;
		}
		Batch.Model = Model;
		Batch.bCar = Model.StartsWith(TEXT("SM_Car"));
		Batch.bTree = Model.StartsWith(TEXT("SM_Tree"));
		Batch.bRoom = Model.StartsWith(TEXT("SM_Room"));
		Batch.bFlat = Model.StartsWith(TEXT("SM_Road"));
		const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
		if (!Entry.Value.IsValid() || !Entry.Value->TryGetArray(Rows))
		{
			continue;
		}
		Batch.At.Reserve(Rows->Num());
		for (const TSharedPtr<FJsonValue>& RowValue : *Rows)
		{
			const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
			if (!RowValue.IsValid() || !RowValue->TryGetArray(Row) || Row->Num() < 3)
			{
				continue;
			}
			if (Batch.bCar && Random.FRand() >= ParkedCars)
			{
				continue;
			}
			const double East = (*Row)[0]->AsNumber(), South = (*Row)[1]->AsNumber();
			const double Angle = FMath::DegreesToRadians((*Row)[2]->AsNumber());
			FVector P = Data.ToWorld(East, South);
			// the front through the same axis mapping as the position
			const FVector Front = Data.ToWorld(East + FMath::Cos(Angle), South + FMath::Sin(Angle)) - P;
			P.Z = Batch.bFlat ? RoadZ : Batch.bCar ? KerbZ : SidewalkZ;
			P.Z += Row->Num() > 4 ? (*Row)[4]->AsNumber() * 100.0 : 0.0; // sunken gardens, garages
			const double Scale = Row->Num() > 3 ? (*Row)[3]->AsNumber() : 1.0;
			Batch.At.Emplace(FRotator(0.f, Front.Rotation().Yaw, 0.f), P, FVector(Scale));
		}
		Count += Batch.At.Num();
		Batches.Add(MoveTemp(Batch));
	}
	for (const FBatch& Batch : Batches)
	{
		UHierarchicalInstancedStaticMeshComponent* C =
			MakeInstances(Batch.Mesh, !Batch.bFlat && !Batch.bRoom, Batch.bRoom ? RoomCullDistance : Batch.bCar ? CarCullDistance : Batch.bTree ? TreeCullDistance : PropCullDistance);
		if (Batch.Paint)
		{
			C->SetMaterial(0, Batch.Paint); // art/ASSETS.md: the paint is the first slot of the cars
		}
		if (Batch.bFlat)
		{
			C->SetCastShadow(false);
		}
		C->AddInstances(Batch.At, false, true);
		if (Batch.bCar)
		{
			CarComponents.Add(C, Batch.Model);
		}
	}
	// lamps of the covered places: garages, entrance halls
	const TArray<TSharedPtr<FJsonValue>>* Lights = nullptr;
	if (Data.Root->TryGetArrayField(TEXT("lights"), Lights))
	{
		for (const TSharedPtr<FJsonValue>& RowValue : *Lights)
		{
			const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
			if (!RowValue.IsValid() || !RowValue->TryGetArray(Row) || Row->Num() < 5)
			{
				continue;
			}
			FVector P = Data.ToWorld((*Row)[0]->AsNumber(), (*Row)[1]->AsNumber());
			P.Z = (*Row)[2]->AsNumber() * 100.0;
			if (Row->Num() > 5) // a room: see Tick
			{
				RoomLamps.Add({P, float((*Row)[3]->AsNumber()), float((*Row)[4]->AsNumber()) * 100.f});
				continue;
			}
			UPointLightComponent* Lamp = MakeLamp();
			Lamp->SetIntensity(float((*Row)[3]->AsNumber()));
			Lamp->SetAttenuationRadius(float((*Row)[4]->AsNumber()) * 100.f);
			Lamp->MaxDrawDistance = LampCullDistance;
			Lamp->MaxDistanceFadeRange = LampCullDistance * 0.2f;
			Lamp->RegisterComponent();
			Lamp->SetWorldLocation(P);
		}
	}
	for (int32 i = 0; i < NumRoomLights && !RoomLamps.IsEmpty(); ++i)
	{
		UPointLightComponent* Lamp = MakeLamp();
		Lamp->SetVisibility(false);
		Lamp->RegisterComponent();
		RoomLights.Add(Lamp);
		RoomLit.Add(INDEX_NONE);
	}
	UE_LOG(LogStreetScene, Log, TEXT("Street scene: %d things placed%s%s"), Count,
		Missing.IsEmpty() ? TEXT("") : TEXT("; models not imported yet: "), *FString::Join(Missing, TEXT(", ")));
}

UPointLightComponent* AStreetScene::MakeLamp()
{
	UPointLightComponent* Lamp = NewObject<UPointLightComponent>(this);
	Lamp->SetupAttachment(Root);
	Lamp->SetMobility(EComponentMobility::Movable);
	Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Lamp->SetLightColor(FLinearColor(1.f, 0.93f, 0.82f));
	Lamp->SetCastShadows(false);
	return Lamp;
}

void AStreetScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Pawn || RoomLights.IsEmpty())
	{
		return;
	}
	// the rooms of the player's own floor come first: a storey counts as much as four rooms in between
	const FVector Eye = Pawn->GetActorLocation() + FVector(0.0, 0.0, 200.0);
	TArray<TPair<double, int32>> Near;
	for (int32 i = 0; i < RoomLamps.Num(); ++i)
	{
		const FVector D = RoomLamps[i].At - Eye;
		const double Far = D.Size2D() + FMath::Max(0.0, FMath::Abs(D.Z) - 150.0) * 12.0;
		if (Far < RoomLampDistance)
		{
			Near.Emplace(Far, i);
		}
	}
	Near.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
	Near.SetNum(FMath::Min(Near.Num(), RoomLights.Num()));
	// a lamp that already shines keeps its light: nothing flickers while one walks
	TArray<int32> Wanted;
	for (const TPair<double, int32>& One : Near)
	{
		Wanted.Add(One.Value);
	}
	for (int32& Lamp : RoomLit)
	{
		if (Wanted.RemoveSingle(Lamp) == 0)
		{
			Lamp = INDEX_NONE;
		}
	}
	if (!Weather)
	{
		TActorIterator<ACityWeather> It(GetWorld());
		Weather = It ? *It : nullptr;
	}
	// by day the sun must stay the stronger one: with brighter lamps the camera would show night outside the windows
	const float Share = Weather ? FMath::Lerp(0.02f, 0.35f, Weather->GetNight()) : 0.35f;
	for (int32 k = 0; k < RoomLights.Num(); ++k)
	{
		if (RoomLit[k] == INDEX_NONE && !Wanted.IsEmpty())
		{
			RoomLit[k] = Wanted[0];
			Wanted.RemoveAt(0);
			const FRoomLamp& Lamp = RoomLamps[RoomLit[k]];
			RoomLights[k]->SetWorldLocation(Lamp.At);
			RoomLights[k]->SetAttenuationRadius(Lamp.Reach);
		}
		if (RoomLit[k] != INDEX_NONE)
		{
			RoomLights[k]->SetIntensity(RoomLamps[RoomLit[k]].Candelas * Share);
		}
		RoomLights[k]->SetVisibility(RoomLit[k] != INDEX_NONE);
	}
}

bool AStreetScene::TakeCar(const FVector& At, float Reach, FTransform& OutPlace, FString& OutModel, UMaterialInterface*& OutPaint)
{
	UHierarchicalInstancedStaticMeshComponent* Best = nullptr;
	int32 BestIndex = INDEX_NONE;
	double BestD = Reach;
	for (const TPair<UHierarchicalInstancedStaticMeshComponent*, FString>& Entry : CarComponents)
	{
		for (const int32 Index : Entry.Key->GetInstancesOverlappingSphere(At, Reach, true))
		{
			FTransform Place;
			Entry.Key->GetInstanceTransform(Index, Place, true);
			const double D = FVector::Dist2D(Place.GetLocation(), At);
			if (D < BestD && FMath::Abs(Place.GetLocation().Z - At.Z) < 200.0) // not through the roof of a garage
			{
				Best = Entry.Key;
				BestIndex = Index;
				BestD = D;
				OutPlace = Place;
				OutModel = Entry.Value;
				OutPaint = Entry.Key->GetMaterial(0);
			}
		}
	}
	if (!Best)
	{
		return false;
	}
	Best->RemoveInstance(BestIndex);
	return true;
}
