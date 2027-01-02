#include "ShopInteriors.h"

#include "CityWeather.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Player/DeliverySystem.h"
#include "Player/OnFootPlayer.h"
#include "Transit/CityTraffic.h"
#include "SantaRitaData.h"

DEFINE_LOG_CATEGORY_STATIC(LogShops, Log, All);

namespace
{
	constexpr float Reach = 130.f, SaySeconds = 5.f;

	struct FGoods
	{
		const TCHAR* Key;
		const TCHAR* Italian;
		const TCHAR* English;
		const TCHAR* ItalianAfter;
		const TCHAR* EnglishAfter;
		int32 Price;
		float Health, Energy; // points; seconds of faster running
	};
	const FGoods Goods[] = {
		{TEXT("coffee"), TEXT("un caff\u00E8"), TEXT("a coffee"), TEXT("Che buon caff\u00E8! Per un minuto corri pi\u00F9 forte"), TEXT("Good coffee! For a minute you run faster"), 1, 10.f, 60.f},
		{TEXT("meal"), TEXT("un piatto caldo"), TEXT("a hot meal"), TEXT("Buonissimo! Ti senti molto meglio"), TEXT("Delicious! You feel much better"), 12, 60.f, 90.f},
		{TEXT("bread"), TEXT("una focaccia"), TEXT("a focaccia"), TEXT("Ancora calda!"), TEXT("Still warm!"), 2, 20.f, 0.f},
		{TEXT("cake"), TEXT("una fetta di torta"), TEXT("a slice of cake"), TEXT("Una vera golosit\u00E0"), TEXT("A real treat"), 4, 25.f, 0.f},
		{TEXT("icecream"), TEXT("un gelato"), TEXT("an ice cream"), TEXT("Gianduia e nocciola: perfetto"), TEXT("Gianduia and hazelnut: perfect"), 3, 15.f, 30.f},
		{TEXT("groceries"), TEXT("la spesa"), TEXT("groceries"), TEXT("Spesa fatta: hai mangiato qualcosa"), TEXT("Shopping done: you had a bite"), 8, 40.f, 0.f},
		{TEXT("fruit"), TEXT("due mele"), TEXT("two apples"), TEXT("Fresche fresche"), TEXT("Nice and fresh"), 2, 20.f, 0.f},
		{TEXT("medicine"), TEXT("medicazioni"), TEXT("first aid"), TEXT("Come nuovo"), TEXT("As good as new"), 15, 100.f, 0.f},
		{TEXT("care"), TEXT("una visita"), TEXT("an examination"), TEXT("Tutto a posto: come nuovo"), TEXT("All fine: as good as new"), 20, 100.f, 0.f},
		{TEXT("haircut"), TEXT("un taglio di capelli"), TEXT("a haircut"), TEXT("Stai benissimo"), TEXT("You look great"), 18, 5.f, 0.f},
		{TEXT("laundry"), TEXT("un lavaggio"), TEXT("a wash"), TEXT("Vestiti puliti e profumati"), TEXT("Clean clothes"), 5, 0.f, 0.f},
		{TEXT("clothes"), TEXT("una maglia"), TEXT("a top"), TEXT("Ti sta proprio bene"), TEXT("It suits you"), 25, 0.f, 0.f},
		{TEXT("book"), TEXT("un giallo"), TEXT("a crime novel"), TEXT("Buona lettura!"), TEXT("Enjoy the book!"), 10, 0.f, 0.f},
		{TEXT("things"), TEXT("un regalo"), TEXT("a present"), TEXT("Che bel pensiero"), TEXT("How thoughtful"), 12, 0.f, 0.f},
	};

	struct FWare
	{
		const TCHAR* Key;
		const TCHAR* Italian;
		const TCHAR* English;
		int32 Price;
		float Health;
	};
	constexpr int32 SettleBase = 60, SettlePerLevel = 60; // euros: less than an arrest (Transit/CityTraffic)
	const FWare Wares[] = {
		{TEXT("groceries"), TEXT("un pacco di pasta"), TEXT("a packet of pasta"), 1, 8.f},
		{TEXT("groceries"), TEXT("i grissini"), TEXT("breadsticks"), 2, 8.f},
		{TEXT("groceries"), TEXT("una toma"), TEXT("a toma cheese"), 6, 20.f},
		{TEXT("groceries"), TEXT("i gianduiotti"), TEXT("gianduiotti chocolates"), 5, 15.f},
		{TEXT("groceries"), TEXT("una bottiglia d'acqua"), TEXT("a bottle of water"), 1, 5.f},
		{TEXT("groceries"), TEXT("una crema alle nocciole"), TEXT("a hazelnut spread"), 4, 15.f},
		{TEXT("groceries"), TEXT("il latte"), TEXT("milk"), 2, 8.f},
		{TEXT("fruit"), TEXT("le mele"), TEXT("apples"), 2, 12.f},
		{TEXT("fruit"), TEXT("i pomodori"), TEXT("tomatoes"), 3, 12.f},
		{TEXT("fruit"), TEXT("i peperoni"), TEXT("peppers"), 3, 10.f},
		{TEXT("book"), TEXT("un giallo"), TEXT("a crime novel"), 10, 0.f},
		{TEXT("book"), TEXT("una guida di Torino"), TEXT("a guide to Turin"), 14, 0.f},
		{TEXT("book"), TEXT("un quaderno"), TEXT("a notebook"), 3, 0.f},
		{TEXT("clothes"), TEXT("una maglia"), TEXT("a top"), 25, 0.f},
		{TEXT("clothes"), TEXT("una sciarpa"), TEXT("a scarf"), 12, 0.f},
		{TEXT("clothes"), TEXT("un paio di jeans"), TEXT("a pair of jeans"), 40, 0.f},
		{TEXT("things"), TEXT("una scatola"), TEXT("a box"), 6, 0.f},
		{TEXT("things"), TEXT("un vaso"), TEXT("a vase"), 12, 0.f},
		{TEXT("things"), TEXT("una lampadina"), TEXT("a light bulb"), 4, 0.f},
	};

	const FGoods& GoodsOf(const FString& Key)
	{
		for (const FGoods& One : Goods)
		{
			if (Key == One.Key)
			{
				return One;
			}
		}
		return Goods[UE_ARRAY_COUNT(Goods) - 1];
	}

	double Number(const TArray<TSharedPtr<FJsonValue>>& List, int32 Index) { return List.IsValidIndex(Index) ? List[Index]->AsNumber() : 0.0; }
}

bool ShopHours::Of(const FString& Sells, bool bBig, int32 Shop, const FCityDay& Day, FVector2D& Morning, FVector2D& Afternoon)
{
	const bool bSunday = CityCalendar::IsFeast(Day), bFerragosto = Day.Month == 8 && Day.Date == 15, bChristmas = (Day.Month == 12 && Day.Date == 25) || (Day.Month == 1 && Day.Date == 1);
	const bool bEve = Day.Month == 12 && Day.Date >= 8 && Day.Date <= 24;	   // open on Sundays too
	const float Early = 0.5f * FMath::RoundToFloat(2.f * (CityCalendar::Chance(1, Shop, 40) - 0.5f)); // each shop half an hour one way or the other
	const int32 Rest = int32(CityCalendar::Chance(1, Shop, 41) * 5);							   // weekly day off of bars and restaurants
	auto Two = [&](float A, float B, float C, float D)
	{
		Morning = FVector2D(A + Early, B);
		Afternoon = FVector2D(C, D + Early);
		return true;
	};
	auto All = [&](float A, float B)
	{
		Morning = FVector2D(A, B);
		Afternoon = FVector2D::ZeroVector;
		return true;
	};
	if (Sells == TEXT("care") || Sells == TEXT("police"))
	{
		return All(0.f, 24.f);
	}
	if (bChristmas)
	{
		return false;
	}
	if (bBig)
	{
		return bFerragosto ? All(8.5f, 13.f) : bSunday ? All(9.f, 20.f) : All(8.f, 21.f);
	}
	// closed for the holidays: two or three weeks around the middle of August
	if (Day.Month == 8 && Day.Date >= 7 && Day.Date <= 25 && CityCalendar::Chance(1, Shop, 42) < (Sells == TEXT("medicine") ? 0.25f : 0.6f))
	{
		return false;
	}
	if (Sells == TEXT("coffee"))
	{
		return Day.Weekday == Rest || (bSunday && CityCalendar::Chance(1, Shop, 43) < 0.35f) ? false : All((bSunday ? 8.f : 6.5f) + Early, 20.f + 4.f * FMath::RoundToFloat(CityCalendar::Chance(1, Shop, 44)) - 0.5f);
	}
	if (Sells == TEXT("meal"))
	{
		return Day.Weekday == Rest / 2 ? false : Two(12.f, 14.5f, 19.f, 23.f);
	}
	if (Sells == TEXT("icecream"))
	{
		const bool bCold = Day.Month <= 2 || Day.Month >= 11;
		return bCold && Day.Weekday < 3 ? false : All(12.f, bCold ? 19.5f : 23.5f);
	}
	if (Sells == TEXT("bread") || Sells == TEXT("cake"))
	{
		return bSunday ? (Sells == TEXT("cake") ? All(8.f, 13.f) : false) : Two(7.5f, 13.f, 16.f, 19.5f);
	}
	if (Sells == TEXT("laundry"))
	{
		return All(7.f, 22.f); // by the coin
	}
	if (bSunday && !bEve)
	{
		return false;
	}
	if (Sells == TEXT("medicine"))
	{
		return Day.Weekday == 5 ? All(9.f, 12.5f) : Two(9.f, 12.5f, 15.f, 19.5f);
	}
	if (Sells == TEXT("haircut"))
	{
		return Day.Weekday == 0 ? false : All(9.f + Early, 19.f);
	}
	if (Sells == TEXT("groceries") || Sells == TEXT("fruit"))
	{
		return Two(8.5f, 13.f, 15.5f, 19.5f);
	}
	Two(9.5f, 12.5f, 15.5f, 19.5f);
	if (Day.Weekday == 0 && !bEve)
	{
		Morning = FVector2D::ZeroVector;
	}
	return true;
}

bool ShopHours::IsOpen(const FString& Sells, bool bBig, int32 Shop, const FCityDay& Day, float Hour)
{
	FVector2D A, B;
	return Of(Sells, bBig, Shop, Day, A, B) && ((Hour >= A.X && Hour < A.Y) || (Hour >= B.X && Hour < B.Y));
}

AShopInteriors::AShopInteriors()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	for (int32 i = 0; i < NumLights; ++i)
	{
		UPointLightComponent* Light = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Light%d"), i));
		Light->SetupAttachment(Root);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetLightColor(FLinearColor(1.f, 0.93f, 0.82f));
		Light->SetIntensity(0.f);
		Light->SetAttenuationRadius(650.f);
		Light->SetSourceRadius(40.f);
		Light->SetCastShadows(false);
		Light->SetVisibility(false);
		Lights.Add(Light);
	}
	for (int32 i = 0; i < NumGuests; ++i)
	{
		USceneComponent* Chair = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("Chair%d"), i));
		Chair->SetupAttachment(Root);
		Chair->SetMobility(EComponentMobility::Movable);
		Chairs.Add(Chair);
	}
	for (int32 i = 0; i < NumShoppers; ++i)
	{
		USceneComponent* C = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("Feet%d"), i));
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		Feet.Add(C);
	}
	for (int32 i = 0; i < NumKeepers; ++i)
	{
		USceneComponent* Stand = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("Stand%d"), i));
		Stand->SetupAttachment(Root);
		Stand->SetMobility(EComponentMobility::Movable);
		Stands.Add(Stand);
	}
}

void AShopInteriors::BeginPlay()
{
	Super::BeginPlay();
	FSantaRitaData Data, File;
	if (!Data.Load(GetWorld()) || !File.Load(GetWorld(), ShopFile, Data.AxisMode))
	{
		return;
	}
	double Floor = 0.08;
	File.Root->TryGetNumberField(TEXT("floor"), Floor);
	TArray<UStaticMesh*> Meshes;
	TArray<TArray<FTransform>> Places;
	for (const TSharedPtr<FJsonValue>& V : File.Array(TEXT("pieces")))
	{
		const FString Name = V->AsString();
		PieceNames.Add(Name);
		Meshes.Add(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Shops/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet));
	}
	Places.SetNum(Meshes.Num());
	const int32 Table = PieceNames.Find(TEXT("SM_Shop_Table_Set"));
	const int32 Lamp = PieceNames.Find(TEXT("SM_Shop_Ceiling_Light"));
	for (const TSharedPtr<FJsonValue>& V : File.Array(TEXT("shops")))
	{
		const TSharedPtr<FJsonObject> Shop = V->AsObject();
		double E, S, RE, RS, OE, OS, W, D, TX, TY;
		if (!Shop.IsValid() || !FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("corner")), E, S) || !FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("right")), RE, RS) ||
			!FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("out")), OE, OS) || !FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("size")), W, D) ||
			!FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("till")), TX, TY))
		{
			continue;
		}
		FShopRoom Room;
		Shop->TryGetStringField(TEXT("name"), Room.Name);
		Shop->TryGetStringField(TEXT("sells"), Room.Sells);
		Room.Corner = File.ToWorld(E, S, Floor);
		Room.Right = (File.ToWorld(E + RE, S + RS, Floor) - Room.Corner).GetSafeNormal();
		Room.In = -(File.ToWorld(E + OE, S + OS, Floor) - Room.Corner).GetSafeNormal();
		Room.Size = FVector2D(W, D) * 100.0;
		auto At = [&Room](double X, double Y) { return Room.Corner + Room.Right * (X * 100.0) + Room.In * (Y * 100.0); };
		const FVector Faces[] = {-Room.In, Room.Right, Room.In, -Room.Right}; // the street, right, the back, left
		Room.Till = At(TX, TY);
		double F0 = 0.0, F1 = W;
		FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("front")), F0, F1);
		Room.Door = At((F0 + F1) * 0.5, 0.0);
		double WX = W * 0.5, WY = 2.0;
		FSantaRitaData::ReadPoint(Shop->TryGetField(TEXT("wake")), WX, WY);
		Room.Wake = At(WX, WY);
		Room.bService = Room.Sells == TEXT("care") || Room.Sells == TEXT("police");
		Room.bBig = Room.Sells == TEXT("groceries") && Room.Size.X > 950.0;
		// as the pieces of City/FacadeKit: x along the wall from its left end, front +X outwards
		Room.Shutter = FTransform(FRotationMatrix::MakeFromXZ(-Room.In, FVector::UpVector).Rotator(), At(F0, 0.0), FVector(1.0, (F1 - F0) / 4.5, 1.0));
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (Shop->TryGetArrayField(TEXT("keepers"), List))
		{
			for (const TSharedPtr<FJsonValue>& K : *List)
			{
				const TArray<TSharedPtr<FJsonValue>>& N = K->AsArray();
				Room.Keepers.Emplace(At(Number(N, 0), Number(N, 1)), Faces[int32(Number(N, 2)) & 3]);
			}
		}
		if (Shop->TryGetArrayField(TEXT("items"), List))
		{
			for (const TSharedPtr<FJsonValue>& I : *List)
			{
				const TArray<TSharedPtr<FJsonValue>>& N = I->AsArray();
				const int32 Piece = int32(Number(N, 0));
				if (!Places.IsValidIndex(Piece))
				{
					continue;
				}
				FVector Spot = At(Number(N, 1), Number(N, 2));
				if (Piece == Lamp)
				{
					Spot.Z += (3.3 - Floor) * 100.0;
					Room.Lamps.Add(Spot - FVector(0.0, 0.0, 45.0));
				}
				else if (Meshes[Piece] && PieceNames[Piece] != TEXT("SM_Shop_Front"))
				{
					// a model has its front on +X: its box turned as it stands in the room
					const FBox Box = Meshes[Piece]->GetBoundingBox();
					const FVector Way = Faces[int32(Number(N, 3)) & 3], Across(-Way.Y, Way.X, 0.0);
					FBox2D Taken(ForceInit);
					for (int32 Corner = 0; Corner < 4; ++Corner)
					{
						const FVector P = Spot + Way * (Corner & 1 ? Box.Max.X : Box.Min.X) + Across * (Corner & 2 ? Box.Max.Y : Box.Min.Y) - Room.Corner;
						Taken += FVector2D(P | Room.Right, P | Room.In);
					}
					Room.Things.Add(Taken);
					for (const TCHAR* One : {TEXT("_Shelf_"), TEXT("_Wall_"), TEXT("Fridge"), TEXT("Freezer"), TEXT("Fruit_Stand"), TEXT("Clothes_Rail")})
					{
						if (PieceNames[Piece].Contains(One) && !PieceNames[Piece].Contains(TEXT("Bottle")))
						{
							Room.Shelves.Add(Taken);
							break;
						}
					}
				}
				if (PieceNames[Piece] == TEXT("SM_Shop_Waiting_Chairs"))
				{
					const FVector Way = Faces[int32(Number(N, 3)) & 3], Across(-Way.Y, Way.X, 0.0);
					for (const double Side : {-60.0, 0.0, 60.0})
					{
						Room.Seats.Emplace(Spot + Way * 30.0 + Across * Side, Way);
					}
				}
				if (Piece == Table)
				{
					const FVector Way = Faces[int32(Number(N, 3)) & 3]; // the two chairs are before and behind it
					Room.Seats.Emplace(Spot + Way * 62.0, -Way);
					Room.Seats.Emplace(Spot - Way * 62.0, Way);
				}
				// the front of a model is its +X
				Places[Piece].Add(FTransform(FRotationMatrix::MakeFromXZ(Faces[int32(Number(N, 3)) & 3], FVector::UpVector).Rotator(), Spot));
			}
		}
		Rooms.Add(MoveTemp(Room));
	}
	int32 Pieces = 0, Missing = 0;
	for (int32 i = 0; i < Meshes.Num(); ++i)
	{
		if (Places[i].IsEmpty())
		{
			continue;
		}
		if (!Meshes[i])
		{
			++Missing;
			UE_LOG(LogShops, Warning, TEXT("Shops: %s is not imported"), *PieceNames[i]);
			continue;
		}
		UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		C->SetupAttachment(Root);
		C->SetStaticMesh(Meshes[i]);
		C->SetCollisionProfileName(i == Lamp ? TEXT("NoCollision") : TEXT("BlockAll"));
		C->SetCullDistances(int32(DrawDistance * 0.8f), int32(DrawDistance));
		C->bAffectDistanceFieldLighting = false;
		C->RegisterComponent();
		C->AddInstances(Places[i], false, true);
		Pieces += Places[i].Num();
	}
	Shutters = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
	Shutters->SetupAttachment(Root);
	Shutters->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Shops/SM_Shop_Shutter.SM_Shop_Shutter"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	Shutters->SetCollisionProfileName(TEXT("BlockAll"));
	Shutters->SetCullDistances(25000, 30000);
	Shutters->RegisterComponent();
	for (int32 i = 0; i < NumKeepers; ++i)
	{
		People.AddDefaulted_GetRef().Build(this, Stands[i], (i * 3 + 1) % FWalkingBody::NumLooks, 0.f, i, EWearer::Indoors);
		Stands[i]->SetVisibility(false, true);
	}
	for (int32 i = 0; i < NumGuests; ++i)
	{
		Guests.AddDefaulted_GetRef().Build(this, Chairs[i], i * 5 + 2, 0.f, i * 3 + 1, EWearer::Indoors);
		Chairs[i]->SetVisibility(false, true);
	}
	Shoppers.SetNum(NumShoppers);
	for (int32 i = 0; i < NumShoppers; ++i)
	{
		Shoppers[i].Dress = (i * 3 + 2) % FWalkingBody::NumLooks;
		Shoppers[i].Clothes = (i * 5 + 3) % 8;
		Browsing.AddDefaulted_GetRef().Build(this, Feet[i], Shoppers[i].Dress, 0.f, Shoppers[i].Clothes);
		Feet[i]->SetVisibility(false, true);
	}
	UE_LOG(LogShops, Log, TEXT("Shops: %d one can enter, %d pieces of furniture (%d models missing)"), Rooms.Num(), Pieces, Missing);
}

FString AShopInteriors::GetShop(int32 Index, FVector& Door, FVector& Till, FVector& In) const
{
	if (!Rooms.IsValidIndex(Index))
	{
		return FString();
	}
	const FShopRoom& Room = Rooms[Index];
	Door = Room.Door;
	Till = Room.Till;
	In = Room.In;
	return FString::Printf(TEXT("%s (%s, %.1f x %.1f m)"), *Room.Name, *Room.Sells, Room.Size.X / 100.0, Room.Size.Y / 100.0);
}

int32 AShopInteriors::CountOpen() const
{
	int32 Count = 0;
	for (const FShopRoom& Room : Rooms)
	{
		Count += Room.bOpen;
	}
	return Count;
}

void AShopInteriors::OpenAndClose(const FVector& Eye)
{
	if (!Weather)
	{
		if (TActorIterator<ACityWeather> It(GetWorld()); It)
		{
			Weather = *It;
		}
		return;
	}
	bool bChanged = false;
	for (int32 i = 0; i < Rooms.Num(); ++i)
	{
		FShopRoom& Room = Rooms[i];
		bool bOpen = ShopHours::IsOpen(Room.Sells, Room.bBig, i, Weather->GetDay(), Weather->GetHour());
		if (!bOpen && Room.bOpen)
		{
			// nobody is locked in: the shop waits for its last customer
			const FVector From = Eye - Room.Corner;
			const double X = From | Room.Right, Y = From | Room.In;
			bOpen = X > -100.0 && X < Room.Size.X + 100.0 && Y > -150.0 && Y < Room.Size.Y + 50.0 && FMath::Abs(From.Z) < 300.0;
		}
		bChanged |= bOpen != Room.bOpen;
		Room.bOpen = bOpen;
	}
	if (bChanged)
	{
		TArray<FTransform> Down;
		for (const FShopRoom& Room : Rooms)
		{
			if (!Room.bOpen)
			{
				Down.Add(Room.Shutter);
			}
		}
		Shutters->ClearInstances();
		Shutters->AddInstances(Down, false, true);
	}
}

void AShopInteriors::Place(const FVector& Eye)
{
	OpenAndClose(Eye);
	TArray<int32> Near;
	for (int32 i = 0; i < Rooms.Num(); ++i)
	{
		if (Rooms[i].bOpen && FVector::Dist2D(Rooms[i].Corner, Eye) < DrawDistance)
		{
			Near.Add(i);
		}
	}
	TArray<TPair<float, FVector>> Lamps;
	TArray<TPair<float, TPair<FVector, FVector>>> Keepers;
	for (const int32 i : Near)
	{
		for (const FVector& One : Rooms[i].Lamps)
		{
			Lamps.Emplace(float(FVector::Dist(One, Eye)), One);
		}
		for (const TPair<FVector, FVector>& One : Rooms[i].Keepers)
		{
			Keepers.Emplace(float(FVector::Dist(One.Key, Eye)), One);
		}
	}
	Lamps.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
	Keepers.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
	// a lamp close to one already lit gives nothing more: the light reaches 6.5 m
	TArray<FVector> Lit;
	for (int32 i = 0; i < Lamps.Num() && Lit.Num() < Lights.Num(); ++i)
	{
		if (!Lit.ContainsByPredicate([&](const FVector& L) { return FVector::Dist(L, Lamps[i].Value) < 340.0; }))
		{
			Lit.Add(Lamps[i].Value);
		}
	}
	for (int32 i = 0; i < Lights.Num(); ++i)
	{
		Lights[i]->SetVisibility(Lit.IsValidIndex(i));
		if (Lit.IsValidIndex(i))
		{
			Lights[i]->SetWorldLocation(Lit[i]);
			Lights[i]->SetIntensity(Brightness);
		}
	}
	// who already stands at one of the nearest tills stays there: the baker does not change while one looks
	TArray<int32> Free;
	const int32 Wanted = FMath::Min(Keepers.Num(), Stands.Num());
	TArray<bool> Served;
	Served.Init(false, Wanted);
	for (int32 k = 0; k < Stands.Num(); ++k)
	{
		int32 Found = INDEX_NONE;
		for (int32 i = 0; i < Wanted && Stands[k]->IsVisible(); ++i)
		{
			if (!Served[i] && Stands[k]->GetComponentLocation().Equals(Keepers[i].Value.Key, 1.0))
			{
				Found = i;
			}
		}
		if (Found != INDEX_NONE)
		{
			Served[Found] = true;
		}
		else
		{
			Free.Add(k);
		}
	}
	for (int32 i = 0; i < Wanted; ++i)
	{
		if (!Served[i] && !Free.IsEmpty())
		{
			USceneComponent* Stand = Stands[Free.Pop()];
			Stand->SetWorldLocationAndRotation(Keepers[i].Value.Key, Keepers[i].Value.Value.Rotation());
			Stand->SetVisibility(true, true);
		}
	}
	for (const int32 k : Free)
	{
		Stands[k]->SetVisibility(false, true);
	}
}

void AShopInteriors::Seat(const FVector& Eye)
{
	if (!Weather)
	{
		return;
	}
	const float Hour = Weather->GetHour();
	auto Rush = [Hour](float At, float Wide) { return FMath::Exp(-FMath::Square((Hour - At) / Wide)); };
	struct FTaken
	{
		double Away;
		FVector At, Way;
	};
	TArray<FTaken> Taken;
	for (int32 i = 0; i < Rooms.Num(); ++i)
	{
		const FShopRoom& Room = Rooms[i];
		if (!Room.bOpen || Room.Seats.IsEmpty() || FVector::Dist2D(Room.Corner, Eye) > DrawDistance * 0.7f)
		{
			continue;
		}
		const bool bMeal = Room.Sells == TEXT("meal");
		const float Full = Room.bService ? 0.4f : bMeal ? 0.75f * FMath::Max(Rush(13.f, 0.9f), Rush(20.7f, 1.4f)) : 0.12f + 0.5f * FMath::Max3(Rush(8.3f, 1.2f), Rush(13.f, 1.f), Rush(18.8f, 1.2f));
		for (int32 k = 0; k < Room.Seats.Num(); ++k)
		{
			// they come and go: each one stays half an hour or so
			if (CityCalendar::Chance(Weather->GetDay().Index * 48 + int32(Hour * 2.f + CityCalendar::Chance(1, k, 61)), i * 64 + k, 60) < Full)
			{
				Taken.Add({FVector::Dist(Room.Seats[k].Key, Eye), Room.Seats[k].Key, Room.Seats[k].Value});
			}
		}
	}
	Taken.Sort([](const FTaken& A, const FTaken& B) { return A.Away < B.Away; });
	Taken.SetNum(FMath::Min(Taken.Num(), Chairs.Num()));
	TArray<int32> Free;
	for (int32 k = 0; k < Chairs.Num(); ++k)
	{
		const int32 Found = Chairs[k]->IsVisible() ? Taken.IndexOfByPredicate([&](const FTaken& T) { return T.At.Equals(Chairs[k]->GetComponentLocation(), 1.0); }) : INDEX_NONE;
		if (Found != INDEX_NONE)
		{
			Taken.RemoveAt(Found);
		}
		else
		{
			Free.Add(k);
		}
	}
	for (const FTaken& T : Taken)
	{
		if (!Free.IsEmpty())
		{
			USceneComponent* Chair = Chairs[Free.Pop()];
			Chair->SetWorldLocationAndRotation(T.At, T.Way.Rotation());
			Chair->SetVisibility(true, true);
		}
	}
	for (const int32 k : Free)
	{
		Chairs[k]->SetVisibility(false, true);
	}
}

namespace
{
	constexpr double Cell = 40.0; // cm
}

// which parts of the floor one can walk on
void AShopInteriors::Survey(const FShopRoom& Room)
{
	Cells = FIntPoint(FMath::FloorToInt(Room.Size.X / Cell), FMath::FloorToInt(Room.Size.Y / Cell));
	const int32 Count = Cells.X * Cells.Y;
	TArray<uint8> Empty;
	Empty.SetNumZeroed(Count);
	Open.Init(0, Count);
	Goals.Reset();
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector2D P((i % Cells.X + 0.5) * Cell, (i / Cells.X + 0.5) * Cell);
		bool bOk = P.X > 30.0 && P.Y > 70.0 && P.X < Room.Size.X - 30.0 && P.Y < Room.Size.Y - 30.0;
		for (const FBox2D& Thing : Room.Things)
		{
			bOk = bOk && Thing.ComputeSquaredDistanceToPoint(P) > FMath::Square(26.0);
		}
		// not behind the counter
		for (const TPair<FVector, FVector>& Keeper : Room.Keepers)
		{
			bOk = bOk && FVector2D::Distance(P, FVector2D((Keeper.Key - Room.Corner) | Room.Right, (Keeper.Key - Room.Corner) | Room.In)) > 75.0;
			// a counter across the shop: the whole strip where they stand is theirs
			bOk = bOk && (Room.bBig || (Keeper.Value | Room.In) > -0.5 || FMath::Abs(P.Y - ((Keeper.Key - Room.Corner) | Room.In)) > 55.0);
		}
		Empty[i] = bOk;
	}
	// from the door inwards
	Entrance = INDEX_NONE;
	const double DoorX = (Room.Door - Room.Corner) | Room.Right;
	TArray<int32> Next;
	for (int32 y = 1; y < FMath::Min(6, Cells.Y) && Next.IsEmpty(); ++y)
	{
		const int32 i = y * Cells.X + FMath::Clamp(int32(DoorX / Cell), 0, Cells.X - 1);
		if (Empty[i])
		{
			Next.Add(i);
			Open[i] = 1;
			Entrance = i;
		}
	}
	while (!Next.IsEmpty())
	{
		const int32 i = Next.Pop(), X = i % Cells.X, Y = i / Cells.X;
		for (const FIntPoint& D : {FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1)})
		{
			const int32 j = (Y + D.Y) * Cells.X + X + D.X;
			if (X + D.X >= 0 && X + D.X < Cells.X && Y + D.Y >= 0 && Y + D.Y < Cells.Y && Empty[j] && !Open[j])
			{
				Open[j] = 1;
				Next.Add(j);
			}
		}
	}
	LineUp(Room);
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector2D P((i % Cells.X + 0.5) * Cell, (i / Cells.X + 0.5) * Cell);
		if (Open[i] && P.Y > 150.0 && Room.Things.ContainsByPredicate([&P](const FBox2D& T) { return T.ComputeSquaredDistanceToPoint(P) < FMath::Square(75.0); }))
		{
			Goals.Add(i);
		}
	}
}

// the line from the till: 75 cm from one to the next, as straight as the furniture allows
void AShopInteriors::LineUp(const FShopRoom& Room)
{
	Spots.Reset();
	Queue.Reset();
	const FVector2D Till((Room.Till - Room.Corner) | Room.Right, (Room.Till - Room.Corner) | Room.In);
	FVector2D Along = FVector2D::ZeroVector;
	while (Spots.Num() < 5)
	{
		double Best = Spots.IsEmpty() ? -130.0 : 0.0; // the first within reach of the till, the others not doubling back
		FVector2D Found = FVector2D::ZeroVector;
		for (int32 i = 0; i < Open.Num(); ++i)
		{
			const FVector2D P((i % Cells.X + 0.5) * Cell, (i / Cells.X + 0.5) * Cell);
			if (!Open[i])
			{
				continue;
			}
			double Worth = -FVector2D::Distance(P, Till);
			if (!Spots.IsEmpty())
			{
				const FVector2D Step = P - Spots.Last();
				const bool bNear = Step.Size() > 66.0 && Step.Size() < 100.0;
				if (!bNear || Spots.ContainsByPredicate([&P](const FVector2D& Q) { return FVector2D::Distance(P, Q) < 66.0; }) || !Clear(Spots.Last(), P))
				{
					continue;
				}
				Worth = 1.01 + (Along.IsZero() ? FVector2D::DotProduct(Step.GetSafeNormal(), (Spots[0] - Till).GetSafeNormal()) : FVector2D::DotProduct(Step.GetSafeNormal(), Along)) - Step.Size() * 0.002;
			}
			if (Worth > Best)
			{
				Best = Worth;
				Found = P;
			}
		}
		if (Found.IsZero())
		{
			break;
		}
		if (!Spots.IsEmpty())
		{
			Along = (Found - Spots.Last()).GetSafeNormal();
		}
		Spots.Add(Found);
	}
}

bool AShopInteriors::Clear(const FVector2D& A, const FVector2D& B) const
{
	const int32 Steps = FMath::CeilToInt(FVector2D::Distance(A, B) / 12.0);
	for (int32 i = 0; i <= Steps; ++i)
	{
		const FVector2D P = FMath::Lerp(A, B, Steps ? double(i) / Steps : 0.0);
		const int32 X = int32(P.X / Cell), Y = int32(P.Y / Cell);
		if (X < 0 || Y < 0 || X >= Cells.X || Y >= Cells.Y || !Open[Y * Cells.X + X])
		{
			return false;
		}
	}
	return true;
}

// to another shelf, by the shortest way on the free cells
void AShopInteriors::Send(FShopper& One)
{
	One.Way.Reset();
	One.Wait = FMath::FRandRange(4.f, 13.f);
	if (Goals.IsEmpty())
	{
		return;
	}
	if (One.Does == FShopper::EDoes::Looks && --One.Left < 0 && Queue.Num() < Spots.Num() && Here != Busy)
	{
		// enough: to the till. While the player waits there nobody passes in front
		One.Does = FShopper::EDoes::Queues;
		One.Place = INDEX_NONE;
		Queue.Add(int32(&One - Shoppers.GetData()));
		return;
	}
	const int32 Goal = Goals[FMath::RandHelper(Goals.Num())];
	if (!GoTo(One, Goal))
	{
		return;
	}
	// what they will look at: the nearest piece
	double Best = 1e9;
	const FVector2D End((Goal % Cells.X + 0.5) * Cell, (Goal / Cells.X + 0.5) * Cell);
	for (const FBox2D& Thing : Rooms[Busy].Things)
	{
		const FVector2D To = Thing.GetClosestPointTo(End) - End;
		if (To.SizeSquared() < Best)
		{
			Best = To.SizeSquared();
			One.Look = To.GetSafeNormal();
		}
	}
}

bool AShopInteriors::GoTo(FShopper& One, int32 Goal)
{
	One.Way.Reset();
	const int32 Start = int32(One.At.Y / Cell) * Cells.X + int32(One.At.X / Cell);
	if (!Open.IsValidIndex(Start) || !Open.IsValidIndex(Goal) || Start == Goal)
	{
		return false;
	}
	TArray<int32> From, Next;
	From.Init(INDEX_NONE, Open.Num());
	From[Goal] = Goal;
	Next.Add(Goal); // from the goal back to where they are: the way comes out in the right order
	for (int32 q = 0; q < Next.Num() && From[Start] == INDEX_NONE; ++q)
	{
		const int32 i = Next[q], X = i % Cells.X, Y = i / Cells.X;
		for (const FIntPoint& D : {FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1)})
		{
			const int32 j = (Y + D.Y) * Cells.X + X + D.X;
			if (X + D.X >= 0 && X + D.X < Cells.X && Y + D.Y >= 0 && Y + D.Y < Cells.Y && Open[j] && From[j] == INDEX_NONE)
			{
				From[j] = i;
				Next.Add(j);
			}
		}
	}
	if (From[Start] == INDEX_NONE)
	{
		return false;
	}
	auto Middle = [this](int32 i) { return FVector2D((i % Cells.X + 0.5) * Cell, (i / Cells.X + 0.5) * Cell); };
	// straight on as long as nothing is in between
	TArray<FVector2D> Corners;
	FVector2D Corner = One.At;
	for (int32 i = Start; i != Goal; i = From[i])
	{
		if (!Clear(Corner, Middle(From[i])))
		{
			Corner = Middle(i);
			Corners.Add(Corner);
		}
	}
	Corners.Add(Middle(Goal));
	for (int32 i = Corners.Num() - 1; i >= 0; --i)
	{
		One.Way.Add(Corners[i]);
	}
	return true;
}

// the queue moves on, the first one pays and goes out
void AShopInteriors::Serve(float DeltaSeconds)
{
	const FShopRoom& Room = Rooms[Busy];
	Queue.RemoveAll([this](int32 i) { return i >= Inside; });
	const FVector2D Till((Room.Till - Room.Corner) | Room.Right, (Room.Till - Room.Corner) | Room.In);
	for (int32 k = 0; k < Queue.Num(); ++k)
	{
		FShopper& One = Shoppers[Queue[k]];
		if (One.Place != k)
		{
			One.Place = k;
			GoTo(One, int32(Spots[k].Y / Cell) * Cells.X + int32(Spots[k].X / Cell));
		}
		One.Look = ((k > 0 ? Spots[k - 1] : Till) - Spots[k]).GetSafeNormal();
		if (k == 0 && One.Look.IsZero())
		{
			One.Look = FVector2D(0.0, 1.0);
		}
	}
	if (!Queue.IsEmpty() && Shoppers[Queue[0]].Way.IsEmpty() && (Paying += DeltaSeconds) > 4.f)
	{
		Paying = 0.f;
		FShopper& One = Shoppers[Queue[0]];
		Queue.RemoveAt(0);
		Ahead = FMath::Max(0, Ahead - 1);
		One.Does = FShopper::EDoes::Leaves;
		GoTo(One, Entrance);
	}
	if (Here != Busy)
	{
		Ahead = Queue.Num(); // whoever is there when the player comes
	}
	Ahead = FMath::Min(Ahead, Queue.Num());
}

void AShopInteriors::Browse(const FVector& Eye)
{
	if (!Weather)
	{
		return;
	}
	int32 Nearest = INDEX_NONE;
	double Best = 2500.0;
	for (int32 i = 0; i < Rooms.Num(); ++i)
	{
		const FShopRoom& Room = Rooms[i];
		const FVector Middle = Room.Corner + Room.Right * (Room.Size.X * 0.5) + Room.In * (Room.Size.Y * 0.5);
		const double Away = FMath::Max(0.0, FVector::Dist2D(Middle, Eye) - Room.Size.GetMax() * 0.5) - (i == Busy ? 150.0 : 0.0);
		if (Room.bOpen && !Room.bService && Away < Best)
		{
			Best = Away;
			Nearest = i;
		}
	}
	int32 Want = 0;
	if (Nearest != INDEX_NONE)
	{
		const FShopRoom& Room = Rooms[Nearest];
		if (Nearest != Busy)
		{
			Survey(Room);
			Inside = Ahead = 0;
			Paying = 0.f;
		}
		const float Hour = Weather->GetHour();
		auto Rush = [Hour](float At, float Wide) { return FMath::Exp(-FMath::Square((Hour - At) / Wide)); };
		const float Full = 0.3f + 0.7f * FMath::Max(Rush(11.f, 1.4f), Rush(18.f, 1.5f));
		const float Many = FMath::Min(float(NumShoppers), float(Room.Size.X * Room.Size.Y) / 1e4f / (Room.bBig ? 22.f : 30.f) + 0.6f) * Full;
		Want = Goals.Num() < 4 ? 0 : FMath::Clamp(FMath::FloorToInt(Many + CityCalendar::Chance(Weather->GetDay().Index * 48 + int32(Hour * 2.f), Nearest, 62)), 0, NumShoppers);
	}
	const bool bJustCome = Busy != Nearest;
	Busy = Nearest;
	for (int32 i = Inside; i < Want; ++i)
	{
		FShopper& One = Shoppers[i];
		const int32 G = Goals[FMath::RandHelper(Goals.Num())];
		One.At = FVector2D((G % Cells.X + 0.5) * Cell, (G / Cells.X + 0.5) * Cell);
		One.Does = FShopper::EDoes::Looks;
		One.Left = FMath::RandRange(1, 4);
		if (bJustCome && Queue.Num() < FMath::Min(Spots.Num(), FMath::RoundToInt(Want * 0.4f)))
		{
			// some were at the till before the player came
			One.Does = FShopper::EDoes::Queues;
			One.Place = Queue.Num();
			One.At = Spots[One.Place];
			One.Way.Reset();
			Queue.Add(i);
			continue;
		}
		Send(One);
	}
	Inside = Want;
	for (int32 i = 0; i < NumShoppers; ++i)
	{
		const bool bThere = i < Inside && Shoppers[i].Does != FShopper::EDoes::Away;
		if (Feet[i]->IsVisible() != bThere)
		{
			Feet[i]->SetVisibility(bThere, true);
		}
	}
}

AShopInteriors::EWelcome AShopInteriors::Welcome(int32 Shop, int32 Look, int32 Clothes)
{
	if (Shop != Busy || !Open.IsValidIndex(Entrance))
	{
		return EWelcome::Unseen;
	}
	for (int32 i = 0; i < Inside; ++i)
	{
		FShopper& One = Shoppers[i];
		if (One.Does == FShopper::EDoes::Away && Browsing[i].Dress(Look, Clothes))
		{
			One.Dress = Look;
			One.Clothes = Clothes;
			One.At = FVector2D((Entrance % Cells.X + 0.5) * Cell, (Entrance / Cells.X + 0.5) * Cell);
			One.Does = FShopper::EDoes::Looks;
			One.Left = FMath::RandRange(1, 4);
			Feet[i]->SetWorldRotation(FRotator(0.f, float(Rooms[Busy].In.Rotation().Yaw), 0.f));
			Feet[i]->SetVisibility(true, true);
			Send(One);
			return EWelcome::Taken;
		}
	}
	return EWelcome::Full;
}

bool AShopInteriors::TakeLeaver(FShopLeaver& Out)
{
	if (Leavers.IsEmpty())
	{
		return false;
	}
	Out = Leavers.Pop();
	return true;
}

void AShopInteriors::Walk(float DeltaSeconds)
{
	if (!Rooms.IsValidIndex(Busy))
	{
		return;
	}
	const FShopRoom& Room = Rooms[Busy];
	Serve(DeltaSeconds);
	for (int32 i = 0; i < Inside; ++i)
	{
		FShopper& One = Shoppers[i];
		if (One.Does == FShopper::EDoes::Leaves && One.Way.IsEmpty())
		{
			One.Does = FShopper::EDoes::Away;
			One.Wait = FMath::FRandRange(20.f, 45.f); // the place is free for a passer-by
			FShopLeaver& Leaver = Leavers.AddDefaulted_GetRef();
			Leaver.Shop = Busy;
			Leaver.Look = One.Dress;
			Leaver.Clothes = One.Clothes;
			Leaver.At = Room.Corner + Room.Right * One.At.X + Room.In * One.At.Y;
			Feet[i]->SetVisibility(false, true);
		}
		if (One.Does == FShopper::EDoes::Away)
		{
			if ((One.Wait -= DeltaSeconds) <= 0.f)
			{
				// somebody else comes in
				One.Does = FShopper::EDoes::Looks;
				One.Left = FMath::RandRange(1, 4);
				Feet[i]->SetVisibility(true, true);
				Send(One);
			}
			continue;
		}
		FVector2D Way = One.Look;
		const bool bGoes = !One.Way.IsEmpty();
		if (bGoes)
		{
			const FVector2D To = One.Way.Last() - One.At;
			const double Step = (78.0 + 6.0 * i) * DeltaSeconds;
			if (To.Size() <= Step)
			{
				One.At = One.Way.Pop();
			}
			else
			{
				Way = To.GetSafeNormal();
				One.At += Way * Step;
			}
			One.Walked += float(Step);
		}
		else if (One.Does == FShopper::EDoes::Looks && (One.Wait -= DeltaSeconds) <= 0.f)
		{
			Send(One);
		}
		const FVector Facing = Room.Right * Way.X + Room.In * Way.Y;
		const float Before = float(Feet[i]->GetComponentRotation().Yaw);
		const float Turn = FMath::Clamp(FMath::FindDeltaAngleDegrees(Before, float(Facing.Rotation().Yaw)), -300.f * DeltaSeconds, 300.f * DeltaSeconds);
		Feet[i]->SetWorldLocationAndRotation(Room.Corner + Room.Right * One.At.X + Room.In * One.At.Y, FRotator(0.f, Before + Turn, 0.f));
		FWalkingBody& Body = Browsing[i];
		Body.Swing(One.Walked, bGoes ? 0.7f : 0.f);
		if (!bGoes && One.Does == FShopper::EDoes::Looks)
		{
			// takes something from the shelf, looks at it
			const float Take = FMath::SmoothStep(0.1f, 0.7f, FMath::Sin(Clock * 0.9f + 2.1f * i));
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(24.f, 44.f, Take), FMath::Lerp(24.f, 6.f, Take));
		}
	}
}

FString AShopInteriors::FindService(const FString& Kind, FVector Near, FVector& At, FVector& Way) const
{
	const FShopRoom* Found = nullptr;
	for (const FShopRoom& Room : Rooms)
	{
		if (Room.bService && Room.Sells == Kind && (!Found || FVector::Dist2D(Room.Door, Near) < FVector::Dist2D(Found->Door, Near)))
		{
			Found = &Room;
		}
	}
	if (!Found)
	{
		return FString();
	}
	At = Found->Wake;
	Way = -Found->In;
	return Found->Name;
}

TArray<FVector> AShopInteriors::GetShoppers() const
{
	TArray<FVector> All;
	for (int32 i = 0; i < Inside; ++i)
	{
		if (Shoppers[i].Does != FShopper::EDoes::Away)
		{
			All.Add(Feet[i]->GetComponentLocation());
		}
	}
	return All;
}

void AShopInteriors::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SayTime = FMath::Max(0.f, SayTime - DeltaSeconds);
	Clock += DeltaSeconds;
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Pawn || Rooms.IsEmpty())
	{
		return;
	}
	if (!Purse)
	{
		if (TActorIterator<ADeliverySystem> It(GetWorld()); It)
		{
			Purse = *It;
		}
	}
	const FVector At = Pawn->GetActorLocation();
	if ((NextLook -= DeltaSeconds) <= 0.f)
	{
		NextLook = 0.5f;
		Place(At);
		Seat(At);
		Browse(At);
	}
	Walk(DeltaSeconds);
	Here = Shut = INDEX_NONE;
	if (Pawn->IsA(AOnFootPlayer::StaticClass()))
	{
		for (int32 i = 0; i < Rooms.Num(); ++i)
		{
			if (FVector::Dist2D(Rooms[i].Till, At) < Reach && FMath::Abs(At.Z - Rooms[i].Till.Z) < 200.0)
			{
				Here = i;
			}
			else if (!Rooms[i].bOpen && FVector::Dist2D(Rooms[i].Door, At) < 260.0 && FMath::Abs(At.Z - Rooms[i].Till.Z) < 200.0)
			{
				Shut = i;
			}
		}
	}
	LookAtShelves(Pawn);
	for (int32 k = 0; k < Guests.Num(); ++k)
	{
		if (Chairs[k]->IsVisible())
		{
			// eating and drinking: the right hand goes from the table to the mouth
			FWalkingBody& Body = Guests[k];
			Body.Sit(47.f, 6.f);
			if (Around != INDEX_NONE && Rooms[Around].bService)
			{
				// waiting, the hands on the knees
				Body.Reach(FWalkingBody::RightArm, 34.f, 40.f);
				Body.Reach(FWalkingBody::LeftArm, 34.f, 40.f);
				continue;
			}
			const float Bite = FMath::SmoothStep(0.55f, 0.85f, FMath::Sin(Clock * (0.9f + 0.07f * k) + 1.7f * k));
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(38.f, 22.f, Bite), FMath::Lerp(22.f, -8.f, Bite));
			Body.Reach(FWalkingBody::LeftArm, 38.f, 23.f);
		}
	}
	for (int32 k = 0; k < People.Num(); ++k)
	{
		if (Stands[k]->IsVisible())
		{
			// busy with the hands
			People[k].Swing(0.f, 0.f);
			const float Beat = Clock * (1.3f + 0.17f * k) + k;
			People[k].Hold(FWalkingBody::RightArm, FRotator(28.f + 9.f * FMath::Sin(Beat), 0.f, 0.f), 62.f + 14.f * FMath::Sin(Beat * 1.7f));
			People[k].Hold(FWalkingBody::LeftArm, FRotator(24.f + 7.f * FMath::Cos(Beat * 0.8f), 0.f, 0.f), 58.f);
		}
	}
}

// which goods are in front of the player; out of the shop the basket is emptied
void AShopInteriors::LookAtShelves(const APawn* Pawn)
{
	Around = Ware = INDEX_NONE;
	if (!Pawn->IsA(AOnFootPlayer::StaticClass()))
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	for (int32 i = 0; i < Rooms.Num() && Around == INDEX_NONE; ++i)
	{
		const FShopRoom& Room = Rooms[i];
		const FVector2D P((At - Room.Corner) | Room.Right, (At - Room.Corner) | Room.In);
		if (P.X > 0.0 && P.Y > 0.0 && P.X < Room.Size.X && P.Y < Room.Size.Y && FMath::Abs(At.Z - Room.Corner.Z) < 250.0)
		{
			Around = i;
			const FVector Eyes = Pawn->GetControlRotation().Vector();
			const FVector2D Way = FVector2D(Eyes | Room.Right, Eyes | Room.In).GetSafeNormal();
			double Best = 0.0;
			for (int32 k = 0; k < Room.Shelves.Num(); ++k)
			{
				const FVector2D To = Room.Shelves[k].GetClosestPointTo(P) - P;
				const double Away = To.Size(), Toward = Away > 1.0 ? (To / Away) | Way : 0.0;
				if (Away < 110.0 && Toward > 0.55 && Toward - Away / 300.0 > Best)
				{
					Best = Toward - Away / 300.0;
					TArray<int32, TInlineAllocator<8>> Mine;
					for (int32 w = 0; w < UE_ARRAY_COUNT(Wares); ++w)
					{
						if (Room.Sells == Wares[w].Key)
						{
							Mine.Add(w);
						}
					}
					Ware = Mine.IsEmpty() ? INDEX_NONE : Mine[k % Mine.Num()];
				}
			}
		}
	}
	if (Owed > 0 && Around != BasketOf)
	{
		Last = BasketOf;
		Say = ESay::Back;
		SayTime = SaySeconds;
		Owed = NumTaken = 0;
		Food = 0.f;
	}
}

FVector AShopInteriors::GetShelf(int32 Shop, int32 Index, FVector& Way) const
{
	if (!Rooms.IsValidIndex(Shop) || Rooms[Shop].Shelves.IsEmpty())
	{
		return FVector::ZeroVector;
	}
	const FShopRoom& Room = Rooms[Shop];
	const FVector2D Middle = Room.Shelves[Index % Room.Shelves.Num()].GetCenter();
	Way = Room.Right * (Middle.X < Room.Size.X * 0.5 ? 1.0 : -1.0); // away from the wall it leans on, usually
	return Room.Corner + Room.Right * Middle.X + Room.In * Middle.Y;
}

bool AShopInteriors::Press()
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	AOnFootPlayer* Player = Controller ? Cast<AOnFootPlayer>(Controller->GetPawn()) : nullptr;
	if (!Player || !Purse)
	{
		return false;
	}
	if (!Rooms.IsValidIndex(Here))
	{
		if (Ware == INDEX_NONE || !Rooms.IsValidIndex(Around) || !Rooms[Around].bOpen)
		{
			return false;
		}
		BasketOf = Around;
		Owed += Wares[Ware].Price;
		Food += Wares[Ware].Health;
		++NumTaken;
		SayTime = 0.f;
		return true;
	}
	if (Here == Busy && Ahead > 0)
	{
		return true; // not their turn yet
	}
	if (Owed > 0)
	{
		Last = Here;
		Say = ESay::Paid;
		SayTime = SaySeconds;
		bPoor = Purse->GetMoney() < Owed;
		if (!bPoor)
		{
			Purse->Pay(Owed);
			Player->Heal(Food);
			Owed = NumTaken = 0;
			Food = 0.f;
		}
		return true;
	}
	if (Rooms[Here].Sells == TEXT("police"))
	{
		TActorIterator<ACityTraffic> Police(GetWorld());
		const int32 Level = Police ? Police->GetWanted() : 0;
		if (Level > 0)
		{
			Last = Here;
			Say = ESay::Settled;
			SayTime = SaySeconds;
			bPoor = Purse->GetMoney() < SettleBase + SettlePerLevel * Level;
			if (!bPoor)
			{
				Purse->Pay(SettleBase + SettlePerLevel * Level);
				Police->Forget();
			}
		}
		return true;
	}
	Say = ESay::Bought;
	const FGoods& One = GoodsOf(Rooms[Here].Sells);
	Last = Here;
	SayTime = SaySeconds;
	bPoor = Purse->GetMoney() < One.Price;
	if (!bPoor)
	{
		Purse->Pay(One.Price);
		Player->Heal(One.Health);
		Player->Energy = FMath::Max(Player->Energy, One.Energy);
	}
	return true;
}

FString AShopInteriors::GetWords(bool bItalian) const
{
	if (SayTime > 0.f && Rooms.IsValidIndex(Last))
	{
		const FGoods& One = GoodsOf(Rooms[Last].Sells);
		if (Say == ESay::Back)
		{
			return bItalian ? TEXT("Hai rimesso a posto quello che non hai pagato") : TEXT("You put back what you had not paid for");
		}
		if (Say == ESay::Settled && !bPoor)
		{
			return bItalian ? TEXT("Verbale firmato: la polizia non ti cerca pi\u00F9") : TEXT("Report signed: the police are no longer looking for you");
		}
		if (Say == ESay::Paid && !bPoor)
		{
			return bItalian ? TEXT("Pagato, grazie e arrivederci!") : TEXT("Paid, thank you and goodbye!");
		}
		return bPoor ? (bItalian ? TEXT("Non hai abbastanza soldi") : TEXT("Not enough money")) : (bItalian ? One.ItalianAfter : One.EnglishAfter);
	}
	if (Rooms.IsValidIndex(Here))
	{
		if (Here == Busy && Ahead > 0)
		{
			return bItalian ? FString::Printf(TEXT("%s: aspetta il tuo turno, %s davanti a te"), *Rooms[Here].Name, Ahead == 1 ? TEXT("una persona") : *FString::Printf(TEXT("%d persone"), Ahead))
							: FString::Printf(TEXT("%s: wait for your turn, %d before you"), *Rooms[Here].Name, Ahead);
		}
		if (Rooms[Here].Sells == TEXT("police"))
		{
			TActorIterator<ACityTraffic> Police(GetWorld());
			const int32 Level = Police ? Police->GetWanted() : 0;
			if (Level == 0)
			{
				return bItalian ? FString::Printf(TEXT("%s: \u00ABBuongiorno. Tutto tranquillo?\u00BB"), *Rooms[Here].Name) : FString::Printf(TEXT("%s: \u00ABGood day. All quiet?\u00BB"), *Rooms[Here].Name);
			}
			return bItalian ? FString::Printf(TEXT("%s   F: mettiti in regola  \u20AC %d"), *Rooms[Here].Name, SettleBase + SettlePerLevel * Level) : FString::Printf(TEXT("%s   F: settle with the police  \u20AC %d"), *Rooms[Here].Name, SettleBase + SettlePerLevel * Level);
		}
		if (Owed > 0)
		{
			return bItalian ? FString::Printf(TEXT("%s   F: paga la spesa, %d cose  \u20AC %d"), *Rooms[Here].Name, NumTaken, Owed) : FString::Printf(TEXT("%s   F: pay for your shopping, %d things  \u20AC %d"), *Rooms[Here].Name, NumTaken, Owed);
		}
		const FGoods& One = GoodsOf(Rooms[Here].Sells);
		return FString::Printf(TEXT("%s   F: %s  \u20AC %d"), *Rooms[Here].Name, bItalian ? One.Italian : One.English, One.Price);
	}
	if (Rooms.IsValidIndex(Around) && Rooms[Around].bOpen)
	{
		const FString Basket = Owed > 0 ? (bItalian ? FString::Printf(TEXT("   (nel cestino: %d, \u20AC %d, si paga alla cassa)"), NumTaken, Owed) : FString::Printf(TEXT("   (basket: %d, \u20AC %d, pay at the till)"), NumTaken, Owed)) : FString();
		if (Ware != INDEX_NONE)
		{
			return bItalian ? FString::Printf(TEXT("F: prendi %s  \u20AC %d%s"), bItalian ? Wares[Ware].Italian : Wares[Ware].English, Wares[Ware].Price, *Basket) : FString::Printf(TEXT("F: take %s  \u20AC %d%s"), bItalian ? Wares[Ware].Italian : Wares[Ware].English, Wares[Ware].Price, *Basket);
		}
		if (Owed > 0)
		{
			return Basket.TrimStart();
		}
	}
	if (Rooms.IsValidIndex(Shut) && Weather)
	{
		// when it opens next
		const FShopRoom& Room = Rooms[Shut];
		for (int32 Later = 0; Later < 30; ++Later)
		{
			const FCityDay Day = CityCalendar::Get(Weather->GetDay().Index + Later);
			FVector2D A, B;
			if (!ShopHours::Of(Room.Sells, Room.bBig, Shut, Day, A, B))
			{
				continue;
			}
			for (const FVector2D& One : {A, B})
			{
				if (One.Y > One.X && (Later > 0 || One.X > Weather->GetHour()))
				{
					const int32 Minutes = FMath::RoundToInt(One.X * 60.0);
					FString When;
					if (Later == 1)
					{
						When = bItalian ? TEXT("domani ") : TEXT("tomorrow ");
					}
					else if (Later > 1)
					{
						When = CityCalendar::Name(Day, bItalian);
						if (int32 Comma; When.FindChar(TEXT(','), Comma))
						{
							When.LeftInline(Comma);
						}
						When += TEXT(" ");
					}
					return bItalian ? FString::Printf(TEXT("%s: chiuso, apre %salle %d:%02d"), *Room.Name, *When, Minutes / 60, Minutes % 60)
									: FString::Printf(TEXT("%s: closed, opens %sat %d:%02d"), *Room.Name, *When, Minutes / 60, Minutes % 60);
				}
			}
		}
	}
	return FString();
}
