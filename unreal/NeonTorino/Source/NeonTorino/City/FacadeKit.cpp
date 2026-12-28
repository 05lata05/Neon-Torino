#include "FacadeKit.h"

#include "CityWeather.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "CityProps.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogFacadeKit, Log, All);

namespace
{
	// batched instances: adding them one by one would rebuild the instance tree every time
	TMap<UHierarchicalInstancedStaticMeshComponent*, TArray<FTransform>> Pending;

	void Queue(UHierarchicalInstancedStaticMeshComponent* Instances, const FTransform& T)
	{
		if (Instances)
		{
			Pending.FindOrAdd(Instances).Add(T);
		}
	}

	// a box: centre, size in cm (out from the wall, along the wall, up), oriented with the wall
	FTransform WallBox(const FVector& Centre, const FRotator& Face, float Out, float Along, float Up)
	{
		return FTransform(Face, Centre, FVector(Out, Along, Up) / 100.f);
	}
}

AFacadeKit::AFacadeKit()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Cube = CubeFinder.Object;
}

TSet<FString> AFacadeKit::ShopsOnShopFronts(UWorld* World)
{
	TSet<FString> Out;
	const AFacadeKit* Kit = nullptr;
	for (TActorIterator<AFacadeKit> It(World); It; ++It)
	{
		Kit = *It;
		break;
	}
	if (!Kit || !Kit->bShopSigns)
	{
		return Out;
	}
	FSantaRitaData File;
	if (!File.Load(World, Kit->LayoutFile, 0)) // positions are not needed: any axis mode
	{
		return Out;
	}
	for (const TSharedPtr<FJsonValue>& B : File.Array(TEXT("buildings")))
	{
		const TArray<TSharedPtr<FJsonValue>>* Walls = nullptr;
		if (!B->AsObject().IsValid() || !B->AsObject()->TryGetArrayField(TEXT("walls"), Walls))
		{
			continue;
		}
		for (const TSharedPtr<FJsonValue>& W : *Walls)
		{
			const TArray<TSharedPtr<FJsonValue>>* Shops = nullptr;
			if (W->AsObject().IsValid() && W->AsObject()->TryGetArrayField(TEXT("shops"), Shops))
			{
				for (const TSharedPtr<FJsonValue>& S : *Shops)
				{
					FString Id;
					if (S->AsObject().IsValid() && S->AsObject()->TryGetStringField(TEXT("osmId"), Id))
					{
						Out.Add(Id);
					}
				}
			}
		}
	}
	FSantaRitaData Fronts;
	if (Fronts.Load(World, Kit->ShopFile, 0))
	{
		for (const TSharedPtr<FJsonValue>& S : Fronts.Array(TEXT("shops")))
		{
			FString Id;
			bool bOwn = false;
			if (S->AsObject().IsValid() && S->AsObject()->TryGetBoolField(TEXT("ownFront"), bOwn) && bOwn && S->AsObject()->TryGetStringField(TEXT("osmId"), Id))
			{
				Out.Add(Id);
			}
		}
	}
	return Out;
}

int32 AFacadeKit::PlaceOwnFronts()
{
	FSantaRitaData Fronts;
	int32 Count = 0;
	if (!Fronts.Load(GetWorld(), ShopFile, Layout.AxisMode))
	{
		return 0;
	}
	for (const TSharedPtr<FJsonValue>& V : Fronts.Array(TEXT("shops")))
	{
		const TSharedPtr<FJsonObject> Shop = V->AsObject();
		double E, S, RE, RS, OE, OS, F0, F1;
		bool bOwn = false;
		FString Name, Category;
		if (!Shop.IsValid() || !Shop->TryGetBoolField(TEXT("ownFront"), bOwn) || !bOwn || !FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("corner")), E, S) ||
			!FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("right")), RE, RS) || !FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("out")), OE, OS) ||
			!FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("front")), F0, F1))
		{
			continue;
		}
		Shop->TryGetStringField(TEXT("name"), Name);
		Shop->TryGetStringField(TEXT("category"), Category);
		const FVector Corner = Layout.ToWorld(E, S);
		const FVector Along = (Layout.ToWorld(E + RE, S + RS) - Corner).GetSafeNormal(), Out = (Layout.ToWorld(E + OE, S + OS) - Corner).GetSafeNormal();
		const FVector Left = Corner + Along * (F0 * 100.0);
		const float Width = float(F1 - F0) * 100.f;
		PlacePiece(TEXT('D'), true, Left, Along, Out, Width, 400.f);
		if (bShopSigns)
		{
			PlaceSign(Name, Category, Left, Along, Out, Width);
		}
		++Count;
	}
	return Count;
}

void AFacadeKit::BeginPlay()
{
	Super::BeginPlay();
	// the axis mapping is found from the gameplay data (its road graph against the imported ground), then reused
	FSantaRitaData Data;
	if (!Data.Load(GetWorld(), DataFile, AxisMode) || !Layout.Load(GetWorld(), LayoutFile, Data.AxisMode))
	{
		return;
	}
	ReadPieces();
	FindArtMeshes();
	PlaceBuildings();
}

void AFacadeKit::ReadPieces()
{
	// slots by piece letter; the asset names and widths come from the layout file's `pieces` table
	auto Slot = [this](TCHAR Letter, TObjectPtr<UStaticMesh>* Mesh, const TCHAR* ArtName, int32 Units)
	{
		FFacadePieceType Type;
		Type.Slot = Mesh;
		Type.ArtName = FName(ArtName);
		Type.Units = Units;
		Pieces.Add(Letter, Type);
	};
	Pieces.Reset();
	Slot(TEXT('W'), &WindowMesh, TEXT("SM_Facade_Window_Shutter"), 1);
	Slot(TEXT('B'), &BalconyMesh, TEXT("SM_Facade_FrenchWindow_Balcony"), 2);
	Slot(TEXT('S'), &ShopMesh, TEXT("SM_Facade_Ground_Shop"), 3);
	Slot(TEXT('D'), &OpenShopMesh, TEXT("SM_Shop_Front"), 3);
	Slot(TEXT('E'), &EntranceMesh, TEXT("SM_Facade_Ground_Entrance"), 2);
	Slot(TEXT('X'), &BlankMesh, TEXT("SM_Facade_Blank"), 1);
	const TSharedPtr<FJsonObject>* Table = nullptr;
	if (!Layout.Root->TryGetObjectField(TEXT("pieces"), Table))
	{
		return;
	}
	for (const auto& Entry : (*Table)->Values) // auto: the type of the key is not the same in every Unreal version
	{
		const FString Key(*Entry.Key);
		if (Key == TEXT("O"))
		{
			continue; // open ground floor, nothing to place
		}
		const TSharedPtr<FJsonObject> Piece = Entry.Value->AsObject();
		FFacadePieceType* Type = Key.Len() == 1 ? Pieces.Find(Key[0]) : nullptr;
		if (!Type || !Piece.IsValid())
		{
			UE_LOG(LogFacadeKit, Warning, TEXT("Facade kit: unknown piece '%s' in the layout file"), *Key);
			continue;
		}
		FString Asset;
		double Units = 0;
		if (Piece->TryGetStringField(TEXT("asset"), Asset))
		{
			Type->ArtName = FName(*Asset);
		}
		if (Piece->TryGetNumberField(TEXT("units"), Units) && Units >= 1)
		{
			Type->Units = int32(Units);
		}
	}
}

void AFacadeKit::FindArtMeshes()
{
	// every static mesh imported by import_art.py, by asset name (the names are unique by art/ASSETS.md)
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	FARFilter Filter;
	Filter.PackagePaths.Add(TEXT("/Game/Art"));
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(UStaticMesh::StaticClass()->GetClassPathName());
	Registry.ScanPathsSynchronous({TEXT("/Game/Art")});
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);

	TArray<FString> Found;
	for (TPair<int32, FFacadePieceType>& Entry : Pieces)
	{
		TObjectPtr<UStaticMesh>& Slot = *Entry.Value.Slot;
		for (int32 i = 0; !Slot && i < Assets.Num(); ++i)
		{
			if (Assets[i].AssetName == Entry.Value.ArtName)
			{
				Slot = Cast<UStaticMesh>(Assets[i].GetSoftObjectPath().TryLoad());
			}
		}
		if (Slot)
		{
			Found.Add(Slot->GetName());
		}
	}
	auto Fill = [&Assets, &Found](TArray<TObjectPtr<UStaticMesh>>& Variants, std::initializer_list<const TCHAR*> Names)
	{
		if (!Variants.IsEmpty())
		{
			return;
		}
		for (const TCHAR* Name : Names)
		{
			for (const FAssetData& Asset : Assets)
			{
				if (Asset.AssetName == FName(Name))
				{
					if (UStaticMesh* Mesh = Cast<UStaticMesh>(Asset.GetSoftObjectPath().TryLoad()))
					{
						Variants.Add(Mesh);
						Found.Add(Mesh->GetName());
					}
				}
			}
		}
	};
	Fill(WindowVariants, {TEXT("SM_Facade_Window_Closed"), TEXT("SM_Facade_Window_Low"), TEXT("SM_Facade_Window_Open")});
	Fill(BalconyVariants, {TEXT("SM_Facade_Balcony_Lattice"), TEXT("SM_Facade_Balcony_Parapet")});
	UE_LOG(LogFacadeKit, Log, TEXT("Facade kit: art pieces in use: %s"), Found.IsEmpty() ? TEXT("none (placeholders)") : *FString::Join(Found, TEXT(", ")));
}

UHierarchicalInstancedStaticMeshComponent* AFacadeKit::MakeInstances(UStaticMesh* Mesh, bool bCollision)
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

UHierarchicalInstancedStaticMeshComponent* AFacadeKit::MakePlaceholder(const FLinearColor& Colour, bool bCollision)
{
	UHierarchicalInstancedStaticMeshComponent* C = MakeInstances(Cube, bCollision);
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
		M->SetVectorParameterValue(TEXT("Color"), Colour);
		C->SetMaterial(0, M);
	}
	return C;
}

UStaticMesh* AFacadeKit::PickMesh(TCHAR Letter, UStaticMesh* Mesh, const FVector& Left) const
{
	if (Letter == TEXT('W') && !WindowVariants.IsEmpty())
	{
		// half down is the most common: two chances, one for each of the others
		const uint32 Hash = uint32(int32(Left.X)) * 73856093u ^ uint32(int32(Left.Y)) * 19349663u ^ uint32(int32(Left.Z)) * 83492791u;
		const int32 Pick = int32((Hash >> 8) % uint32(WindowVariants.Num() + 2)) - 2;
		return Pick < 0 || !WindowVariants[Pick] ? Mesh : WindowVariants[Pick].Get();
	}
	if (Letter == TEXT('B') && BalconyStyle > 0 && BalconyVariants.IsValidIndex(BalconyStyle - 1) && BalconyVariants[BalconyStyle - 1])
	{
		return BalconyVariants[BalconyStyle - 1].Get();
	}
	return Mesh;
}

void AFacadeKit::PlacePiece(TCHAR Letter, bool bGround, const FVector& Left, const FVector& Along, const FVector& Out, float Width, float Height)
{
	if (Letter == TEXT('O'))
	{
		return; // open ground floor: a model of the art track has its own front (tools/facade_kit.mjs)
	}
	FFacadePieceType* Type = Pieces.Find(Letter);
	UStaticMesh* Mesh = Type ? Type->Slot->Get() : nullptr;
	if (!Mesh)
	{
		PlacePlaceholder(Letter, Left, Along, Out, Width, Height);
		return;
	}
	UStaticMesh* const Chosen = PickMesh(Letter, Mesh, Left);
	UHierarchicalInstancedStaticMeshComponent*& Instances = Chosen != Mesh
		? (bGround ? GroundVariants : UpperVariants).FindOrAdd(Chosen)
		: bGround ? Type->GroundInstances : Type->UpperInstances;
	if (!Instances)
	{
		// only the ground floor can be reached by cars and people: the upper floors' pieces need no collision
		Instances = MakeInstances(Chosen, bGround);
	}
	// contract pivot: bottom-left corner seen from the street, front +X, the bay going to the model's −Y; stretched
	// along the wall so that the bay (Units × 1.5 m) fills the slot
	const FRotator Face = FRotationMatrix::MakeFromXZ(Out, FVector::UpVector).Rotator();
	const float Stretch = Width / (Type->Units * UnitCm);
	Queue(Instances, FTransform(Face, Left, FVector(1.f, Stretch, 1.f)));
}

void AFacadeKit::PlacePlaceholder(TCHAR Letter, const FVector& Left, const FVector& Along, const FVector& Out, float Width, float Height)
{
	if (!bPlaceholders)
	{
		return;
	}
	const FRotator Face = FRotationMatrix::MakeFromXZ(Out, FVector::UpVector).Rotator();
	const FVector Mid = Left + Along * (Width * 0.5f);
	const FVector Up = FVector::UpVector;
	switch (Letter)
	{
	case TEXT('B'): // balcony: concrete slab 1.1 m deep at floor level, railing on its front edge
		if (!Slabs)
		{
			Slabs = MakePlaceholder(FLinearColor(0.55f, 0.53f, 0.50f), false);
			Railings = MakePlaceholder(FLinearColor(0.12f, 0.12f, 0.13f), false);
		}
		Queue(Slabs, WallBox(Mid + Out * 55.f + Up * 7.5f, Face, 110.f, Width - 30.f, 15.f));
		Queue(Railings, WallBox(Mid + Out * 108.f + Up * 65.f, Face, 4.f, Width - 30.f, 100.f));
		break;
	case TEXT('D'):
	case TEXT('S'): // shop front: dark shop window up to the sign band
		if (!Glass)
		{
			Glass = MakePlaceholder(FLinearColor(0.03f, 0.05f, 0.07f), true);
		}
		Queue(Glass, WallBox(Mid + Out * 3.f + Up * 170.f, Face, 6.f, Width - 30.f, 320.f));
		break;
	case TEXT('E'): // building entrance: a door 1.6 m wide, 2.5 m tall
		if (!Doors)
		{
			Doors = MakePlaceholder(FLinearColor(0.20f, 0.11f, 0.05f), true);
		}
		Queue(Doors, WallBox(Mid + Out * 3.f + Up * 125.f, Face, 6.f, FMath::Min(Width - 60.f, 160.f), 250.f));
		break;
	case TEXT('W'): // plain window, only when asked for (the facade material already draws them)
		if (bPlaceholderWindows)
		{
			if (!Panes)
			{
				Panes = MakePlaceholder(FLinearColor(0.10f, 0.13f, 0.18f), false);
			}
			Queue(Panes, WallBox(Mid + Out * 2.f + Up * (Height * 0.5f + 10.f), Face, 4.f, Width - 50.f, 140.f));
		}
		break;
	default: // blank bay: nothing to draw
		break;
	}
}

void AFacadeKit::PlaceSign(const FString& Name, const FString& Category, const FVector& Left, const FVector& Along, const FVector& Out, float Width)
{
	// on the sign band at the top of the shop front (3.4–4.0 m), centred on the piece
	const FRotator Face = FRotationMatrix::MakeFromXZ(Out, FVector::UpVector).Rotator();
	const FVector At = Left + Along * (Width * 0.5f) + Out * 8.f + FVector(0, 0, 370.f);
	const int32 Colour = ACityProps::SignColourIndex(Category);
	UHierarchicalInstancedStaticMeshComponent*& Board = Boards.FindOrAdd(Colour);
	if (!Board)
	{
		Board = MakePlaceholder(ACityProps::SignColour(Colour), false);
		if (UMaterialInterface* Shining = ACityWeather::Shining(this, ACityProps::SignColour(Colour)))
		{
			Board->SetMaterial(0, Shining);
		}
	}
	Queue(Board, WallBox(At, Face, 8.f, Width - 30.f, 50.f));

	// the name fits the board: about two thirds of its size per letter; long names in smaller letters, then cut
	const float Size = FMath::Clamp((Width - 60.f) / (0.667f * FMath::Max(1, Name.Len())), 17.f, 30.f);
	const int32 MaxChars = FMath::Max(8, int32((Width - 60.f) / (0.667f * Size) + 0.01f));
	const FString Text = Name.Len() > MaxChars ? Name.Left(MaxChars - 3) + TEXT("...") : Name;
	UTextRenderComponent* Label = NewObject<UTextRenderComponent>(this);
	Label->SetupAttachment(Root);
	Label->RegisterComponent();
	Label->SetWorldLocationAndRotation(At + Out * 5.f, Face);
	Label->SetText(FText::FromString(Text));
	Label->SetHorizontalAlignment(EHTA_Center);
	Label->SetVerticalAlignment(EVRTA_TextCenter);
	Label->SetWorldSize(Size);
	Label->SetTextRenderColor(FColor::White);
	if (UMaterialInterface* Shining = ACityWeather::Letters())
	{
		Label->SetTextMaterial(Shining); // bright at night too
	}
	Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void AFacadeKit::PlaceBuildings()
{
	double UnitM = 1.5;
	Layout.Root->TryGetNumberField(TEXT("unit"), UnitM);
	UnitCm = float(UnitM) * 100.f;
	Pending.Reset();
	int32 Buildings = 0, Walls = 0, Count = 0, Signs = 0, Bad = 0;

	for (const TSharedPtr<FJsonValue>& V : Layout.Array(TEXT("buildings")))
	{
		const TSharedPtr<FJsonObject> Building = V->AsObject();
		const TArray<TSharedPtr<FJsonValue>>* WallList = nullptr;
		double Levels = 0, Ground = 4, Floor = 3;
		if (!Building.IsValid() || !Building->TryGetArrayField(TEXT("walls"), WallList) || !Building->TryGetNumberField(TEXT("levels"), Levels))
		{
			continue;
		}
		Building->TryGetNumberField(TEXT("groundFloorHeight"), Ground);
		Building->TryGetNumberField(TEXT("floorHeight"), Floor);
		++Buildings;
		double Index = Buildings;
		Building->TryGetNumberField(TEXT("building"), Index);
		BalconyStyle = int32(uint32(int32(Index) * 7919 + 13) % uint32(BalconyVariants.Num() + 1));

		for (const TSharedPtr<FJsonValue>& WV : *WallList)
		{
			const TSharedPtr<FJsonObject> Wall = WV->AsObject();
			double FE, FS, TE, TS, NE, NS, Scale = 1;
			FString GroundPieces, UpperPieces;
			if (!Wall.IsValid() || !FSantaRitaData::ReadPoint(Wall->TryGetField(TEXT("from")), FE, FS) ||
				!FSantaRitaData::ReadPoint(Wall->TryGetField(TEXT("to")), TE, TS) ||
				!FSantaRitaData::ReadPoint(Wall->TryGetField(TEXT("normal")), NE, NS) ||
				!Wall->TryGetStringField(TEXT("ground"), GroundPieces) || !Wall->TryGetStringField(TEXT("upper"), UpperPieces))
			{
				++Bad;
				continue;
			}
			Wall->TryGetNumberField(TEXT("scale"), Scale);
			++Walls;

			// the wall in Unreal: its start, its direction, the outward normal (through the same axis mapping, so a
			// mirrored mapping keeps the normal outwards), and the side that is on the left seen from the street
			const FVector From = Layout.ToWorld(FE, FS), To = Layout.ToWorld(TE, TS);
			const FVector Dir = (To - From).GetSafeNormal();
			const FVector Out = (Layout.ToWorld(FE + NE, FS + NS) - From).GetSafeNormal();
			const FVector ModelY = FRotationMatrix::MakeFromXZ(Out, FVector::UpVector).GetUnitAxis(EAxis::Y);
			const bool bLeftAtStart = FVector::DotProduct(Dir, ModelY) < 0; // laid from `from`: going to −Y = left to right
			const FVector Along = -ModelY;
			const float Step = UnitCm * float(Scale);

			// the start of each piece along the wall, in units; the piece's left corner seen from the street
			auto Lay = [&](const FString& Row, bool bGround, float Z, float Height, TArray<FVector>* OutLeft)
			{
				int32 At = 0;
				for (const TCHAR Letter : Row)
				{
					const FFacadePieceType* Type = Pieces.Find(Letter);
					const int32 Units = Type ? Type->Units : 1;
					const FVector A = From + Dir * (At * Step), B = From + Dir * ((At + Units) * Step);
					const FVector Left = (bLeftAtStart ? A : B) + FVector(0, 0, Z);
					PlacePiece(Letter, bGround, Left, Along, Out, Units * Step, Height);
					if (OutLeft)
					{
						OutLeft->Add(Left);
					}
					At += Units;
					++Count;
				}
			};
			TArray<FVector> GroundLeft;
			// the buildings stand at height 0 in the export
			Lay(GroundPieces, true, 0.f, Ground * 100.f, &GroundLeft);
			for (int32 Level = 1; Level < int32(Levels); ++Level)
			{
				Lay(UpperPieces, false, (Ground + (Level - 1) * Floor) * 100.f, Floor * 100.f, nullptr);
			}

			// the real shops on this wall's shop fronts
			const TArray<TSharedPtr<FJsonValue>>* Shops = nullptr;
			if (bShopSigns && Wall->TryGetArrayField(TEXT("shops"), Shops))
			{
				for (const TSharedPtr<FJsonValue>& SV : *Shops)
				{
					const TSharedPtr<FJsonObject> Shop = SV->AsObject();
					double Piece = -1;
					FString Name, Category;
					if (!Shop.IsValid() || !Shop->TryGetNumberField(TEXT("piece"), Piece) || !GroundLeft.IsValidIndex(int32(Piece)) || GroundPieces[0] == TEXT('O') ||
						!Shop->TryGetStringField(TEXT("name"), Name) || Name.IsEmpty())
					{
						continue;
					}
					Shop->TryGetStringField(TEXT("category"), Category);
					const FFacadePieceType* Type = Pieces.Find(GroundPieces[int32(Piece)]);
					PlaceSign(Name, Category, GroundLeft[int32(Piece)], Along, Out, (Type ? Type->Units : 3) * Step);
					++Signs;
				}
			}
		}
	}

	Signs += PlaceOwnFronts();
	for (TPair<UHierarchicalInstancedStaticMeshComponent*, TArray<FTransform>>& Batch : Pending)
	{
		Batch.Key->AddInstances(Batch.Value, false, true);
	}
	Pending.Reset();
	UE_LOG(LogFacadeKit, Log, TEXT("Facade kit: %d buildings, %d walls, %d pieces, %d shop signs (%d walls unreadable)"), Buildings, Walls, Count, Signs, Bad);
}
