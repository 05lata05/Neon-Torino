#include "StreetScene.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "CollisionQueryParams.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Math/RandomStream.h"

DEFINE_LOG_CATEGORY_STATIC(LogStreetScene, Log, All);

AStreetScene::AStreetScene()
{
	PrimaryActorTick.bCanEverTick = false;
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

float AStreetScene::GroundZ(const FVector& Point) const
{
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(StreetSceneGround), false, this);
	const FVector Start(Point.X, Point.Y, 250.f), End(Point.X, Point.Y, -1000.f);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, Start, End, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		return Hit.ImpactPoint.Z;
	}
	return 0.f;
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

	// first every position, then the components: a car must not land on top of one already placed
	struct FBatch
	{
		FString Model;
		UStaticMesh* Mesh = nullptr;
		UMaterialInterface* Paint = nullptr;
		bool bCar = false;
		bool bTree = false;
		bool bFlat = false; // lines painted on the road
		TArray<FTransform> At;
	};
	TArray<FBatch> Batches;
	FRandomStream Random(1982);
	TArray<FString> Missing;
	int32 Count = 0;
	for (const TPair<FString, TSharedPtr<FJsonValue>>& Entry : (*Models)->Values)
	{
		FString Model = Entry.Key, Paint;
		Entry.Key.Split(TEXT("|"), &Model, &Paint);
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
			const FSoftObjectPath* PaintPath = Paints.Find(FName(*(TEXT("MI_") + Paint)));
			Batch.Paint = PaintPath ? Cast<UMaterialInterface>(PaintPath->TryLoad()) : nullptr;
		}
		Batch.Model = Model;
		Batch.bCar = Model.StartsWith(TEXT("SM_Car"));
		Batch.bTree = Model.StartsWith(TEXT("SM_Tree"));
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
			P.Z = GroundZ(P);
			const double Scale = Row->Num() > 3 ? (*Row)[3]->AsNumber() : 1.0;
			Batch.At.Emplace(FRotator(0.f, Front.Rotation().Yaw, 0.f), P, FVector(Scale));
		}
		Count += Batch.At.Num();
		Batches.Add(MoveTemp(Batch));
	}
	for (const FBatch& Batch : Batches)
	{
		UHierarchicalInstancedStaticMeshComponent* C =
			MakeInstances(Batch.Mesh, !Batch.bFlat, Batch.bCar ? CarCullDistance : Batch.bTree ? TreeCullDistance : PropCullDistance);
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
	UE_LOG(LogStreetScene, Log, TEXT("Street scene: %d things placed%s%s"), Count,
		Missing.IsEmpty() ? TEXT("") : TEXT("; models not imported yet: "), *FString::Join(Missing, TEXT(", ")));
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
			if (D < BestD)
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
