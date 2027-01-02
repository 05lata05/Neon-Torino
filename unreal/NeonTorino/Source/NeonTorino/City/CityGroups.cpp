#include "City/CityGroups.h"

#include "City/CityCalendar.h"
#include "City/CityProps.h"
#include "City/CityWeather.h"
#include "City/SantaRitaData.h"
#include "City/ShopInteriors.h"
#include "City/StreetScene.h"
#include "Components/CapsuleComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

DEFINE_LOG_CATEGORY_STATIC(LogGroups, Log, All);

namespace CityGroup
{
	constexpr double Cell = 2000.0, Reach = 7500.0, Watched = 5500.0, Awake = 2500.0; // cm
	constexpr float Pavement = 5.f, BenchSeat = 45.f, ChairSeat = 47.f, ChairAt = 62.f;
	constexpr float Hidden = -2000.f; // a table that is put away waits under the ground
	constexpr int32 LastPrimary = 1, MiddleSchool = 2; // stages of art/tools/rooms.py
	const int32 OldLooks[] = {3, 6}, YoungLooks[] = {1, 2, 4, 5, 7};
	const TCHAR* const Cloths[] = {TEXT("Cloth_Beige"), TEXT("Cloth_Wine"), TEXT("Cloth_Green")};

	FIntPoint CellOf(const FVector& P) { return FIntPoint(FMath::FloorToInt(P.X / Cell), FMath::FloorToInt(P.Y / Cell)); }
	bool Between(float Hour, float From, float To) { return Hour >= From && Hour < To; }
	float Rush(float Hour, float At, float Wide) { return FMath::Exp(-FMath::Square((Hour - At) / Wide)); }

	struct FLine
	{
		const TCHAR *Italian, *English;
	};
	const FLine OldSays[] = {
		{TEXT("Si sieda, si sieda. Il posto c'\u00E8."), TEXT("Sit down, sit down. There is room.")},
		{TEXT("Vengo qui tutti i giorni. La gente passa e io la guardo."), TEXT("I come here every day. People go by and I watch them.")},
		{TEXT("Una volta qui il tram costava cinquanta lire."), TEXT("The tram used to cost fifty lire here.")},
		{TEXT("Le ginocchia dicono che cambia il tempo."), TEXT("My knees say the weather is changing.")}};
	const FLine TableSays[] = {
		{TEXT("Qui il caff\u00E8 lo fanno bene. Ma non lo dica in giro."), TEXT("They make good coffee here. Don't spread the word, though.")},
		{TEXT("Cinque minuti e torno al lavoro. Lo dicevo anche mezz'ora fa."), TEXT("Five minutes and I go back to work. I said so half an hour ago too.")},
		{TEXT("Il tavolo \u00E8 occupato, aspetto un'amica."), TEXT("This table is taken, I am waiting for a friend.")},
		{TEXT("Fuori si sta meglio, finch\u00E9 non passa il tram."), TEXT("It is nicer outside, until the tram goes by.")}};
	const FLine ChatSays[] = {
		{TEXT("Scusi, stavamo parlando."), TEXT("Excuse me, we were talking.")},
		{TEXT("Ci siamo incontrati per caso, \u00E8 un'ora che siamo qui."), TEXT("We met by chance, we have been here for an hour.")},
		{TEXT("Diglielo anche tu, che il parcheggio qui non si trova!"), TEXT("You tell them too: there is no parking to be found here!")},
		{TEXT("Domenica vieni allo stadio o no?"), TEXT("Are you coming to the stadium on Sunday or not?")},
		{TEXT("Va bene, allora ci sentiamo. Ciao, ciao. Ciao!"), TEXT("All right, talk to you soon then. Bye, bye. Bye!")}};
	const FLine ParentSays[] = {
		{TEXT("Escono sempre in ritardo, e con una scarpa slacciata."), TEXT("They always come out late, and with a shoe undone.")},
		{TEXT("Ha visto il messaggio nel gruppo dei genitori? Centoventi, da stamattina."), TEXT("Did you see the message in the parents' group? A hundred and twenty, since this morning.")},
		{TEXT("Oggi merenda al parco, se non piove."), TEXT("A snack in the park today, if it does not rain.")}};
}

using namespace CityGroup;

ACityGroups::ACityGroups()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	for (int32 i = 0; i < NumPeople; ++i)
	{
		UCapsuleComponent* C = CreateDefaultSubobject<UCapsuleComponent>(*FString::Printf(TEXT("Person%d"), i));
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		C->InitCapsuleSize(24.f, 85.f);
		// in the way of who walks, of nothing else
		C->SetCollisionObjectType(ECC_Pawn);
		C->SetCollisionResponseToAllChannels(ECR_Ignore);
		C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		Places.Add(C);
	}
}

void ACityGroups::BeginPlay()
{
	Super::BeginPlay();
	FSantaRitaData Gameplay, Data;
	if (!Gameplay.Load(GetWorld()) || !Data.Load(GetWorld(), TEXT("../import/santa_rita_scatter.json"), Gameplay.AxisMode))
	{
		return;
	}
	for (int32 i = 0; i < NumPeople; ++i)
	{
		if (!People.AddDefaulted_GetRef().Build(this, Places[i], i % FWalkingBody::NumLooks, -85.f, i))
		{
			People.Reset(); // the art is not imported yet
			return;
		}
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(People[i].Trunk);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		Things.Add(C);
		Places[i]->SetVisibility(false, true);
	}
	Guests.SetNum(NumPeople);
	for (bool& bCast : Shadows)
	{
		bCast = true;
	}
	auto Model = [](const TCHAR* Path) { return LoadObject<UStaticMesh>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet); };
	Models = {nullptr, Model(TEXT("/Game/Art/Life/SM_Life_Backpack.SM_Life_Backpack")), Model(TEXT("/Game/Art/Life/SM_Life_Shopping.SM_Life_Shopping")),
		Model(TEXT("/Game/Art/Life/SM_Life_Phone.SM_Life_Phone")), Model(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"))};

	auto Copies = [this](UStaticMesh* Mesh, bool bSolid)
	{
		UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		C->SetupAttachment(Root);
		C->SetStaticMesh(Mesh);
		C->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
		C->SetCullDistances(12000, 15000);
		C->RegisterComponent();
		return C;
	};
	Tables = Copies(Model(TEXT("/Game/Art/Shops/SM_Shop_Table_Set.SM_Shop_Table_Set")), true);
	UStaticMesh* Shade = Model(TEXT("/Game/Art/Life/SM_Life_Umbrella.SM_Life_Umbrella"));
	for (const TCHAR* Cloth : Cloths)
	{
		UHierarchicalInstancedStaticMeshComponent* C = Copies(Shade, false);
		UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Art/Materials/MI_%s.MI_%s"), Cloth, Cloth), nullptr, LOAD_NoWarn | LOAD_Quiet);
		for (int32 k = 0; Shade && Paint && k < Shade->GetStaticMaterials().Num(); ++k)
		{
			if (Shade->GetStaticMaterials()[k].MaterialSlotName.ToString().Contains(TEXT("Cloth")))
			{
				C->SetMaterial(k, Paint);
			}
		}
		Parasols.Add(C);
	}

	auto Read = [this, &Data](const TCHAR* Field, auto&& Fill)
	{
		const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
		for (int32 i = 0; Data.Root->TryGetArrayField(Field, Rows) && i < Rows->Num(); ++i)
		{
			const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
			if (!(*Rows)[i].IsValid() || !(*Rows)[i]->TryGetArray(Row) || Row->Num() < 5)
			{
				continue;
			}
			const double East = (*Row)[0]->AsNumber(), South = (*Row)[1]->AsNumber(), Angle = FMath::DegreesToRadians((*Row)[2]->AsNumber());
			FSite Site;
			Site.At = Data.ToWorld(East, South);
			Site.Yaw = (Data.ToWorld(East + FMath::Cos(Angle), South + FMath::Sin(Angle)) - Site.At).Rotation().Yaw;
			Site.At.Z = Pavement;
			Fill(Site, int32((*Row)[3]->AsNumber()), int32((*Row)[4]->AsNumber()));
			Add(Site);
		}
	};
	// tables first: the copies of the mesh have the numbers of the sites
	Read(TEXT("tables"),
		[](FSite& Site, int32 Shop, int32 Far)
		{
			Site.Kind = Table;
			Site.Shop = Shop;
			Site.bParasol = Far > 0;
		});
	for (FSite& Site : Sites)
	{
		const FTransform Away(FRotator(0.f, Site.Yaw, 0.f), FVector(Site.At.X, Site.At.Y, Hidden));
		Site.Copy = Tables->AddInstance(Away, true);
		const int32 Colour = Site.Shop % Parasols.Num();
		Shades.Emplace(Colour, Site.bParasol ? Parasols[Colour]->AddInstance(Away, true) : INDEX_NONE);
	}
	Read(TEXT("groups"),
		[](FSite& Site, int32 Kind, int32 Stage)
		{
			Site.Kind = Kind == 2 ? Gate : Kind == 1 ? Bar : Street;
			Site.Stage = Stage;
		});
	UE_LOG(LogGroups, Log, TEXT("Groups: %d tables outside, %d places where people stop"), Shades.Num(), Sites.Num() - Shades.Num());
}

int32 ACityGroups::Add(const FSite& Site)
{
	const int32 Index = Sites.Add(Site);
	Cells.FindOrAdd(CellOf(Site.At)).Add(Index);
	return Index;
}

// the ones drawn by the other actors, wherever they put them
void ACityGroups::FindBenches()
{
	bBenches = true;
	TArray<AActor*> From;
	for (TActorIterator<AStreetScene> It(GetWorld()); It; ++It)
	{
		From.Add(*It);
	}
	for (TActorIterator<ACityProps> It(GetWorld()); It; ++It)
	{
		From.Add(*It);
	}
	int32 Num = 0;
	for (const AActor* Actor : From)
	{
		TArray<UInstancedStaticMeshComponent*> Drawn;
		Actor->GetComponents(Drawn);
		for (UInstancedStaticMeshComponent* C : Drawn)
		{
			if (!C->GetStaticMesh() || !C->GetStaticMesh()->GetName().StartsWith(TEXT("SM_Bench_")))
			{
				continue;
			}
			for (int32 i = 0; i < C->GetInstanceCount(); ++i)
			{
				FTransform Here;
				C->GetInstanceTransform(i, Here, true);
				FSite Site;
				Site.Kind = Bench;
				Site.At = Here.GetLocation();
				Site.Yaw = Here.Rotator().Yaw;
				Site.Drawn = C;
				Site.Copy = i;
				Add(Site);
				++Num;
			}
		}
	}
	UE_LOG(LogGroups, Log, TEXT("Groups: %d benches"), Num);
}

bool ACityGroups::IsOut(const FSite& Site) const
{
	return Shops && Shops->IsShopOpen(Site.Shop) && Weather->GetRainAmount() < 0.35f && Weather->GetTemperature() > 3.f;
}

void ACityGroups::PutOut(int32 Index, bool bOut)
{
	FSite& Site = Sites[Index];
	Site.bOut = bOut;
	FTransform Here(FRotator(0.f, Site.Yaw, 0.f), FVector(Site.At.X, Site.At.Y, bOut ? Site.At.Z : Hidden));
	Tables->UpdateInstanceTransform(Site.Copy, Here, true, true, true);
	if (Shades.IsValidIndex(Index) && Shades[Index].Value != INDEX_NONE)
	{
		// the umbrella of City/CityPeople, as large as a parasol: its foot is 10 cm below the pivot
		const FVector Large(1.8f, 1.8f, 3.1f);
		Here.SetScale3D(Large);
		Here.AddToTranslation(FVector(0.0, 0.0, 10.0 * Large.Z));
		Parasols[Shades[Index].Key]->UpdateInstanceTransform(Shades[Index].Value, Here, true, true, true);
	}
}

int32 ACityGroups::Present(int32 Index) const
{
	const FSite& Site = Sites[Index];
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour(), Rain = Weather->GetRainAmount(), Warm = FMath::SmoothStep(2.f, 17.f, Weather->GetTemperature());
	// they stay for half an hour or so, and do not all change at once
	const int32 Slot = Day.Index * 48 + FMath::FloorToInt(Hour * 2.f + CityCalendar::Chance(1, Index, 700));
	auto Dice = [Index](int32 When, int32 What) { return CityCalendar::Chance(When, Index, What); };
	if (Site.Kind == Gate)
	{
		if (!CityCalendar::IsSchool(Day) || Rain > 0.5f)
		{
			return 0;
		}
		const bool bSmall = Site.Stage <= LastPrimary;
		const float Bell = bSmall ? 8.45f : 7.95f, End = bSmall ? 16.3f : 13.9f, Early = 0.25f * Dice(Day.Index, 702), Late = 0.3f * Dice(Day.Index, 703);
		const bool bMorning = Between(Hour, Bell - 0.1f - Early, Bell + 0.06f), bOut = Between(Hour, End - (bSmall ? Early : -0.05f), End + 0.15f + Late);
		if ((!bMorning && !bOut) || Dice(Day.Index, bMorning ? 704 : 705) > 0.85f)
		{
			return 0;
		}
		return (1 << (2 + FMath::Min(2, FMath::FloorToInt(3.f * Dice(Day.Index, 706))))) - 1;
	}
	const float Mine = Dice(Slot, 710), Crowd = Rain > 0.05f ? 0.f : CityCalendar::Crowd(Day, Hour, Rain);
	const bool bParty = Day.Weekday == 4 || Day.Weekday == 5;
	switch (Site.Kind)
	{
	case Bench:
	{
		if (Weather->GetWet() > 0.3f || Mine > (Between(Hour, 7.5f, 21.5f) ? 0.5f : 0.1f) * Crowd * (0.15f + 0.85f * Warm))
		{
			return 0;
		}
		// two, or one at either end
		return Dice(Slot, 711) < 0.45f ? 3 : Dice(Slot, 712) < 0.5f ? 1 : 2;
	}
	case Table:
	{
		if (!Site.bOut || (Rain > 0.03f && !Site.bParasol))
		{
			return 0;
		}
		const float Busy = 0.14f + 0.6f * FMath::Max(FMath::Max3(Rush(Hour, 10.5f, 1.3f), Rush(Hour, 13.f, 1.f), Rush(Hour, 18.6f, 1.3f)), Rush(Hour, 21.f, 1.8f));
		return Mine > Busy * (0.2f + 0.8f * Warm) ? 0 : Dice(Slot, 711) < 0.7f ? 3 : 1;
	}
	case Bar:
	{
		const float Busy = 0.3f * Crowd + 0.35f * Rush(Hour, 18.8f, 1.2f) + (bParty ? 0.5f : 0.15f) * Rush(Hour, 22.3f, 1.4f);
		if (Rain > 0.05f || Mine > Busy)
		{
			return 0;
		}
		break;
	}
	default:
		if (Mine > (Between(Hour, 7.5f, 22.f) ? 0.2f : 0.05f) * Crowd * (0.35f + 0.65f * Warm))
		{
			return 0;
		}
	}
	const float More = Dice(Slot, 713);
	return More < 0.1f && Site.Kind == Bar ? 15 : More < 0.35f ? 7 : 3;
}

ACityGroups::FMember ACityGroups::Who(int32 Index, int32 Seat, int32 Mask, EThing& Thing) const
{
	const FSite& Site = Sites[Index];
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	const int32 Num = FMath::CountBits64(uint64(Mask)), Key = Index * Most + Seat;
	const bool bMorning = Hour < 12.f;
	const int32 Slot = Site.Kind == Gate ? Day.Index * 2 + bMorning : Day.Index * 48 + FMath::FloorToInt(Hour * 2.f + CityCalendar::Chance(1, Index, 700));
	auto Dice = [Slot, Key](int32 What) { return CityCalendar::Chance(Slot, Key, What); };
	FMember One;
	One.Clothes = FMath::FloorToInt(Dice(720) * 8.f);
	One.Look = FMath::FloorToInt(Dice(721) * FWalkingBody::NumLooks) % FWalkingBody::NumLooks;
	One.At = Site.At;
	One.Yaw = Site.Yaw;
	Thing = Nothing;
	const FVector Front = FRotator(0.f, Site.Yaw, 0.f).Vector(), Aside(-Front.Y, Front.X, 0.0);
	if (Site.Kind == Bench)
	{
		// the mornings and the afternoons are of the old; two of them are old together
		const float Old = Between(Hour, 8.f, 12.5f) ? 0.75f : Between(Hour, 14.5f, 19.f) ? 0.55f : 0.15f;
		if (CityCalendar::Chance(Slot, Index, 722) < Old)
		{
			One.Look = OldLooks[(FMath::FloorToInt(CityCalendar::Chance(Slot, Index, 723) * 2.f) + Seat) % 2];
		}
		else
		{
			One.Look = YoungLooks[One.Look % 5];
			Thing = Num == 1 || Dice(724) < 0.3f ? Phone : Nothing;
		}
		One.At += Aside * (Seat == 0 ? -42.0 : 42.0) + Front * 3.0;
		// two who talk sit a little towards each other
		One.Yaw += Num > 1 ? (Seat == 0 ? 14.f : -14.f) : 0.f;
		return One;
	}
	if (Site.Kind == Table)
	{
		One.At += Front * (Seat == 0 ? ChairAt : -ChairAt);
		One.Yaw += Seat == 0 ? 180.f : 0.f;
		Thing = Num == 1 && Dice(724) < 0.5f ? Phone : Cup;
		return One;
	}
	// in a ring, looking at each other; not quite even
	const float Wide = Num == 2 ? 44.f : Num == 3 ? 54.f : 64.f;
	const float Turn = Site.Yaw + 360.f * CityCalendar::Chance(Slot, Index, 725) + 360.f * Seat / Num + 16.f * (Dice(726) - 0.5f);
	One.At += FRotator(0.f, Turn, 0.f).Vector() * Wide;
	One.Yaw = Turn + 180.f + 14.f * (Dice(727) - 0.5f);
	if (Site.Kind == Gate)
	{
		const bool bSmall = Site.Stage <= LastPrimary;
		const float End = bSmall ? 16.3f : 13.9f;
		if (bSmall)
		{
			// a parent, and then the children; before the bell of the afternoon the parents alone
			if (Seat > 0 && (bMorning || Hour > End))
			{
				One.Look = FWalkingBody::FirstChild + (One.Look + Seat) % FWalkingBody::NumChildren;
				Thing = Backpack;
			}
		}
		else
		{
			One.Look = Site.Stage == MiddleSchool ? FWalkingBody::FirstChild + 1 + One.Look % 2 : YoungLooks[One.Look % 5]; // 9 and 10 wear no smock
			Thing = Backpack;
		}
		return One;
	}
	Thing = Dice(724) < 0.18f ? Shopping : Nothing;
	return One;
}

bool ACityGroups::CanSee(const FVector& Eye, const FVector& Ahead, const FVector& Feet) const
{
	const FVector Head = Feet + FVector(0.0, 0.0, 130.0), Way = Head - Eye;
	const double Far = Way.Size();
	if (Far > Watched || (Far > 150.0 && FVector::DotProduct(Way / Far, Ahead) < 0.5))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CityGroups), false, this);
	if (const APlayerController* Controller = GetWorld()->GetFirstPlayerController())
	{
		Params.AddIgnoredActor(Controller->GetPawn());
	}
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByObjectType(Hit, Eye, Head, FCollisionObjectQueryParams(ECC_WorldStatic), Params) || Hit.bStartPenetrating;
}

void ACityGroups::Release(int32 Index)
{
	Guests[Index] = FGuest();
	Places[Index]->SetVisibility(false, true);
	Places[Index]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void ACityGroups::Place(int32 Index, int32 Site, int32 Seat, int32 Mask)
{
	FGuest& Guest = Guests[Index];
	Guest = FGuest();
	Guest.Site = Site;
	Guest.Seat = Seat;
	Guest.Num = FMath::CountBits64(uint64(Mask));
	Guest.Me = Who(Site, Seat, Mask, Guest.Thing);
	Guest.Yaw = Guest.Me.Yaw;
	FWalkingBody& Body = People[Index];
	Body.Dress(Guest.Me.Look, Guest.Me.Clothes);
	Places[Index]->SetVisibility(true, true);
	Places[Index]->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	UStaticMeshComponent* Thing = Things[Index];
	Thing->SetStaticMesh(Models[Guest.Thing]);
	Thing->SetVisibility(Guest.Thing != Nothing);
	Thing->SetRelativeScale3D(Guest.Thing == Cup ? FVector(0.065f, 0.065f, 0.075f) : FVector::OneVector);
	Thing->EmptyOverrideMaterials();
	const FVector Hand(0.f, 0.f, -FWalkingBody::HandAt * Body.GetSize());
	switch (Guest.Thing)
	{
	case Backpack:
		Thing->AttachToComponent(Body.Trunk, FAttachmentTransformRules::KeepRelativeTransform);
		Thing->SetRelativeLocationAndRotation(FVector(0.f, 0.f, Body.Shoulder(true).Z + 85.f), FRotator::ZeroRotator);
		Thing->SetRelativeScale3D(FVector(Body.GetSize()));
		break;
	case Shopping:
		Thing->AttachToComponent(Body.Lower[FWalkingBody::LeftArm], FAttachmentTransformRules::KeepRelativeTransform);
		Thing->SetRelativeLocationAndRotation(Hand, FRotator::ZeroRotator);
		break;
	default: // held upright: placed again at every frame
		if (Guest.Thing == Cup)
		{
			Thing->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/MI_Paint_White.MI_Paint_White"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		}
		Thing->AttachToComponent(Places[Index], FAttachmentTransformRules::KeepRelativeTransform);
		Thing->SetRelativeRotation(FRotator::ZeroRotator);
		break;
	}
	Pose(Index, FVector::ZeroVector, 0.f);
}

void ACityGroups::Look(const FVector& Me, const FVector& Eye, const FVector& Ahead)
{
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	// after a jump in time or place everything may change at once
	const bool bAll = Day.Index != SeenDay || FMath::Abs(Hour - SeenHour) > 0.2f || FVector::Dist(Eye, SeenEye) > 1500.0;
	SeenDay = Day.Index;
	SeenHour = Hour;
	SeenEye = Eye;

	struct FNear
	{
		double Far;
		int32 Site, Mask;
	};
	TArray<FNear> Near;
	TSet<int32> Wanted; // site x Most + seat
	const FIntPoint Mid = CellOf(Me);
	const int32 Cells_ = FMath::CeilToInt(Reach / Cell);
	for (int32 dx = -Cells_; dx <= Cells_; ++dx)
	{
		for (int32 dy = -Cells_; dy <= Cells_; ++dy)
		{
			const TArray<int32>* Here = Cells.Find(Mid + FIntPoint(dx, dy));
			for (int32 k = 0; Here && k < Here->Num(); ++k)
			{
				const int32 Index = (*Here)[k];
				FSite& Site = Sites[Index];
				const double Far = FVector::Dist(Site.At, Me);
				if (Far > Reach)
				{
					continue;
				}
				if (Site.Kind == Table)
				{
					const bool bOut = IsOut(Site);
					// nobody takes away the table of who is sitting at it
					const bool bUsed = !bOut && !bAll && Guests.ContainsByPredicate([Index](const FGuest& G) { return G.Site == Index; });
					if (bOut != Site.bOut && !bUsed && (bAll || !CanSee(Eye, Ahead, Site.At)))
					{
						PutOut(Index, bOut);
					}
				}
				else if (Site.Kind == Bench)
				{
					FTransform Now;
					const UInstancedStaticMeshComponent* Drawn = Site.Drawn.Get();
					if (!Drawn || !Drawn->GetInstanceTransform(Site.Copy, Now, true) || !Now.GetLocation().Equals(Site.At, 5.0) || Now.GetScale3D().X < 0.1)
					{
						continue; // knocked over
					}
				}
				if (const int32 Mask = Present(Index))
				{
					Near.Add({Far, Index, Mask});
				}
			}
		}
	}
	Near.Sort([](const FNear& A, const FNear& B) { return A.Far < B.Far; });
	// whole groups, the nearest first
	int32 Left = NumPeople;
	for (int32 i = 0; i < Near.Num(); ++i)
	{
		const int32 Num = FMath::CountBits64(uint64(Near[i].Mask));
		if (Num > Left)
		{
			Near.SetNum(i);
			break;
		}
		Left -= Num;
		for (int32 Seat = 0; Seat < Most; ++Seat)
		{
			if (Near[i].Mask >> Seat & 1)
			{
				Wanted.Add(Near[i].Site * Most + Seat);
			}
		}
	}
	TSet<int32> Busy; // places where somebody of another half hour is still seen
	for (int32 i = 0; i < NumPeople; ++i)
	{
		const FGuest& Guest = Guests[i];
		if (Guest.Site == INDEX_NONE)
		{
			continue;
		}
		const bool bStays = Wanted.Contains(Guest.Site * Most + Guest.Seat);
		if (bAll || (!bStays && !CanSee(Eye, Ahead, Places[i]->GetComponentLocation() - FVector(0.0, 0.0, 85.0))))
		{
			Release(i);
			continue;
		}
		Busy.Add(Guest.Site);
	}
	int32 Free = 0;
	for (const FNear& One : Near)
	{
		if (Busy.Contains(One.Site) || (!bAll && CanSee(Eye, Ahead, Sites[One.Site].At)))
		{
			continue;
		}
		for (int32 Seat = 0; Seat < Most; ++Seat)
		{
			if (One.Mask >> Seat & 1)
			{
				while (Free < NumPeople && Guests[Free].Site != INDEX_NONE)
				{
					++Free;
				}
				if (Free == NumPeople)
				{
					return;
				}
				Place(Free, One.Site, Seat, One.Mask);
			}
		}
	}
}

void ACityGroups::Scare(FVector At, float Radius)
{
	for (int32 i = 0; i < Guests.Num(); ++i)
	{
		if (Guests[i].Site != INDEX_NONE && FVector::Dist(Places[i]->GetComponentLocation(), At) < Radius)
		{
			Guests[i].Low = 7.f + 3.f * CityCalendar::Chance(0, i, 730);
		}
	}
}

void ACityGroups::Threaten(FVector From, FVector Velocity)
{
	const double Speed = Velocity.Size2D();
	if (Speed < 250.0)
	{
		return;
	}
	const FVector Way = Velocity.GetSafeNormal2D(), Right(-Way.Y, Way.X, 0.0);
	for (int32 i = 0; i < Guests.Num(); ++i)
	{
		FGuest& Guest = Guests[i];
		if (Guest.Site == INDEX_NONE)
		{
			continue;
		}
		const FVector Here = Places[i]->GetComponentLocation(), To = Here - From;
		const double Front = FVector::DotProduct(To, Way), Side = FVector::DotProduct(To, Right);
		// a second and a half before it comes, in a lane two metres wide on each side
		if (FMath::Abs(To.Z) > 300.0 || Front < -250.0 || Front > 300.0 + 1.5 * Speed || FMath::Abs(Side) > 210.0)
		{
			continue;
		}
		Guest.Calm = 2.5f + CityCalendar::Chance(0, i, 731);
		if (!Guest.Goal.IsZero())
		{
			continue;
		}
		const double Sign = FMath::Abs(Side) < 20.0 ? (i % 2 ? 1.0 : -1.0) : FMath::Sign(Side);
		// out of the lane; between a wall and a parked car, as far as there is room
		double Widest = 0.0;
		for (const double Try : {Sign, -Sign})
		{
			const FVector Step = Right * (Try * 300.0 - Side);
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(CityGroupsJump), false, this);
			const bool bHit = GetWorld()->SweepSingleByObjectType(
				Hit, Here, Here + Step, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(25.f), Params);
			const double Room = bHit ? FMath::Max(0.0, Hit.Distance - 10.0) : Step.Size();
			if (Room > Widest + 1.0)
			{
				Widest = Room;
				Guest.Goal = Guest.Off + FVector2D(Step.GetSafeNormal() * Room);
			}
			if (!bHit)
			{
				break;
			}
		}
	}
}

void ACityGroups::Move(FGuest& Guest, float DeltaSeconds)
{
	Guest.Calm = FMath::Max(0.f, Guest.Calm - DeltaSeconds);
	Guest.Low = FMath::Max(0.f, Guest.Low - DeltaSeconds);
	Guest.Down = FMath::FInterpConstantTo(Guest.Down, Guest.Low > 0.f ? 1.f : 0.f, DeltaSeconds, Guest.Low > 0.f ? 4.f : 1.2f);
	if (Guest.Calm <= 0.f)
	{
		Guest.Goal = FVector2D::ZeroVector;
	}
	const FVector2D Left = Guest.Goal - Guest.Off;
	const double Far = Left.Size(), Step = (Guest.Calm > 0.f ? 520.0 : 110.0) * DeltaSeconds;
	if (Far > 1.0)
	{
		Guest.Off += Left * FMath::Min(1.0, Step / Far);
		Guest.Walked += float(FMath::Min(Step, Far));
		Guest.Yaw = FMath::RInterpTo(FRotator(0.f, Guest.Yaw, 0.f), FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Left.Y, Left.X)), 0.f), DeltaSeconds, 12.f).Yaw;
	}
	else
	{
		Guest.Off = Guest.Goal;
		if (Guest.Off.IsZero())
		{
			Guest.Yaw = FMath::RInterpTo(FRotator(0.f, Guest.Yaw, 0.f), FRotator(0.f, Guest.Me.Yaw, 0.f), DeltaSeconds, 6.f).Yaw;
		}
	}
}

void ACityGroups::Pose(int32 Index, const FVector& Me, float DeltaSeconds)
{
	FGuest& Guest = Guests[Index];
	FWalkingBody& Body = People[Index];
	const FSite& Site = Sites[Guest.Site];
	const float Before = Guest.Walked;
	Move(Guest, DeltaSeconds);
	const float Pace = DeltaSeconds > 0.f ? (Guest.Walked - Before) / DeltaSeconds : 0.f;
	const FVector Feet = Guest.Me.At + FVector(Guest.Off.X, Guest.Off.Y, 0.0);
	Places[Index]->SetWorldLocationAndRotation(Feet + FVector(0.0, 0.0, 85.0), FRotator(0.f, Guest.Yaw, 0.f));
	const int32 Key = Guest.Site * Most + Guest.Seat;
	const float Own = Clock * (0.85f + 0.06f * (Key % 6)) + Key * 1.9f;
	const bool bSits = Site.Kind <= Table && Guest.Off.IsZero() && Guest.Down <= 0.f, bOld = FWalkingBody::IsOld(Guest.Me.Look);

	// the turn to speak goes round every few seconds
	const int32 Turn = FMath::FloorToInt(Clock / 4.5f + Guest.Site * 0.37f);
	const bool bSpeaks = Guest.Num > 1 && Turn % Guest.Num == (Site.Kind <= Table ? Guest.Seat % 2 : Guest.Seat);
	// who the player comes near to looks at them
	const FVector To = Me - Feet;
	const float Aside = FMath::FindDeltaAngleDegrees(Guest.Yaw, float(To.Rotation().Yaw));
	const bool bWatches = To.Size2D() < 260.0 && FMath::Abs(Aside) < 110.f && Key % 3 != 0;
	const float Towards = Site.Kind == Bench && Guest.Num > 1 ? (Guest.Seat == 0 ? 18.f : -18.f) : 0.f;
	Guest.Turned = FMath::FInterpTo(Guest.Turned, bWatches ? FMath::Clamp(Aside, -42.f, 42.f) : Towards + 7.f * FMath::Sin(Own * 0.35f), DeltaSeconds, 2.5f);

	const bool bPhone = Guest.Thing == Phone;
	const float Gesture = bSpeaks ? FMath::SmoothStep(-0.2f, 0.7f, FMath::Sin(Own * 2.1f)) : 0.f;
	if (Pace > 5.f)
	{
		Body.Swing(Guest.Walked, FMath::Clamp(Pace / 130.f, 0.3f, 1.6f));
	}
	else if (bSits)
	{
		const bool bBench = Site.Kind == Bench;
		Body.Sit(bBench ? BenchSeat : ChairSeat, bBench ? (bPhone || bOld ? 8.f : -4.f) : 6.f);
		const float Top = Body.ShoulderOverSeat() - 29.f; // the table, from the shoulders
		const float Knee = Body.ShoulderOverSeat() - 14.f;
		if (bPhone)
		{
			Body.Reach(FWalkingBody::RightArm, 30.f, 22.f);
			Body.Reach(FWalkingBody::LeftArm, 31.f + FMath::Sin(Own * 3.f), 27.f);
		}
		else if (bBench)
		{
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(34.f, 30.f, Gesture), FMath::Lerp(Knee, 18.f, Gesture));
			Body.Reach(FWalkingBody::LeftArm, 34.f, Knee);
		}
		else
		{
			const float Sip = bSpeaks ? 0.f : FMath::SmoothStep(0.75f, 0.95f, FMath::Sin(Own * 0.5f));
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(39.f, 21.f, Sip), FMath::Lerp(Top, -8.f, Sip));
			Body.Reach(FWalkingBody::LeftArm, FMath::Lerp(37.f, 30.f, Gesture), FMath::Lerp(Top, 14.f, Gesture));
		}
	}
	else
	{
		Body.Swing(0.f, 0.f);
		const int32 Manner = Key % 4;
		if (bPhone)
		{
			Body.Reach(FWalkingBody::RightArm, 28.f, 20.f);
		}
		else if (bSpeaks)
		{
			Body.Hold(FWalkingBody::RightArm, FRotator(18.f + 26.f * Gesture, 0.f, -6.f), 50.f + 40.f * Gesture);
			if (Guest.Thing != Shopping)
			{
				Body.Hold(FWalkingBody::LeftArm, FRotator(12.f + 18.f * FMath::Max(0.f, FMath::Sin(Own * 1.7f + 1.f)), 0.f, 6.f), 45.f);
			}
		}
		else if (Manner == 0 && Guest.Thing != Shopping) // arms folded
		{
			Body.Hold(FWalkingBody::RightArm, FRotator(26.f, -30.f, 0.f), 88.f);
			Body.Hold(FWalkingBody::LeftArm, FRotator(20.f, 30.f, 0.f), 92.f);
		}
		else if (Manner == 1) // a hand on the strap, or at the chin
		{
			Body.Hold(FWalkingBody::RightArm, FRotator(30.f, 0.f, 0.f), 118.f);
		}
		// the weight on one leg, then on the other
		const float Lean = 2.2f * FMath::Sin(Own * 0.3f);
		Body.Trunk->AddLocalRotation(FRotator(bSpeaks ? -3.f : 0.f, 0.f, Lean));
	}
	if (Guest.Down > 0.f) // on their heels, the arms over the head
	{
		const float D = FMath::SmoothStep(0.f, 1.f, Guest.Down);
		Body.Sit(FMath::Lerp(72.f, 24.f, D) * Body.GetSize(), 42.f * D);
		Body.Hold(0, FRotator(112.f * D, 0.f, 0.f), 138.f * D);
		Body.Hold(1, FRotator(106.f * D, 0.f, 0.f), 134.f * D);
		Body.Hold(FWalkingBody::RightArm, FRotator(150.f * D, 0.f, 0.f), 105.f * D);
		Body.Hold(FWalkingBody::LeftArm, FRotator(146.f * D, 0.f, 0.f), 108.f * D);
	}
	else if (Pace <= 5.f)
	{
		Body.Trunk->AddLocalRotation(FRotator(0.f, Guest.Turned, 0.f));
	}
	if (Guest.Thing == Phone || Guest.Thing == Cup)
	{
		const FVector Palm = Body.Lower[FWalkingBody::RightArm]->GetComponentTransform().TransformPosition(FVector(0.f, 0.f, -FWalkingBody::HandAt * Body.GetSize()));
		Things[Index]->SetRelativeLocationAndRotation(Places[Index]->GetComponentTransform().InverseTransformPosition(Palm) + FVector(4.f, 0.f, Guest.Thing == Cup ? 2.f : 3.f),
			FRotator(Guest.Thing == Phone ? -35.f : 0.f, 0.f, 0.f));
	}
}

void ACityGroups::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (People.IsEmpty())
	{
		return;
	}
	if (!Weather)
	{
		TActorIterator<ACityWeather> It(GetWorld());
		Weather = It ? *It : nullptr;
	}
	if (!Shops)
	{
		TActorIterator<AShopInteriors> It(GetWorld());
		Shops = It ? *It : nullptr;
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Weather || !Pawn)
	{
		return;
	}
	if (!bBenches)
	{
		FindBenches();
	}
	const FVector Me = Pawn->GetActorLocation(), Speed = Pawn->GetVelocity();
	Clock += DeltaSeconds;
	if (Speed.Size2D() > 700.0) // nobody runs so fast: a vehicle
	{
		Threaten(Me, Speed);
	}
	if (Clock >= NextLook)
	{
		NextLook = Clock + 0.25f;
		FVector Eye;
		FRotator Turn;
		Controller->GetPlayerViewPoint(Eye, Turn);
		Look(Me, Eye, Turn.Vector());
	}
	Facing = INDEX_NONE;
	bPupils = false;
	double Best = 230.0;
	for (int32 i = 0; i < NumPeople; ++i)
	{
		const FGuest& Guest = Guests[i];
		if (Guest.Site == INDEX_NONE)
		{
			continue;
		}
		const FVector To = Places[i]->GetComponentLocation() - Me;
		const double Far = To.Size2D();
		const bool bPupil = Sites[Guest.Site].Kind == Gate;
		bPupils |= bPupil && Far < 6000.0;
		// far away only the trunk casts a shadow
		if (const bool bClose = Far < (Shadows[i] ? 2000.0 : 1700.0); bClose != Shadows[i])
		{
			Shadows[i] = bClose;
			Things[i]->SetCastShadow(bClose);
			for (int32 k = 0; k < People[i].Limbs.Num(); ++k)
			{
				People[i].Limbs[k]->SetCastShadow(bClose);
				People[i].Lower[k]->SetCastShadow(bClose);
			}
		}
		if (Far > Awake && Guest.Calm <= 0.f && Guest.Off.IsZero() && Guest.Down <= 0.f && Guest.Low <= 0.f)
		{
			continue;
		}
		Pose(i, Me, DeltaSeconds);
		if (!FWalkingBody::IsChild(Guest.Me.Look) && !(bPupil && Sites[Guest.Site].Stage > LastPrimary) && Far < Best && FMath::Abs(To.Z) < 160.0 &&
			FVector::DotProduct(To.GetSafeNormal2D(), Pawn->GetActorForwardVector()) > 0.5 && Speed.Size2D() < 300.0)
		{
			Best = Far;
			Facing = i;
		}
	}
}

bool ACityGroups::Talk()
{
	if (Facing == INDEX_NONE || Guests[Facing].Site == INDEX_NONE)
	{
		return false;
	}
	const FGuest& Guest = Guests[Facing];
	const EKind Kind = Sites[Guest.Site].Kind;
	const int32 Turn = Guest.Site + Spoken++;
	const FLine& Line = Kind == Gate										  ? ParentSays[Turn % UE_ARRAY_COUNT(ParentSays)]
		: Kind == Table														  ? TableSays[Turn % UE_ARRAY_COUNT(TableSays)]
		: Kind == Bench && FWalkingBody::IsOld(Guest.Me.Look)				  ? OldSays[Turn % UE_ARRAY_COUNT(OldSays)]
																			  : ChatSays[Turn % UE_ARRAY_COUNT(ChatSays)];
	SaidItalian = Line.Italian;
	SaidEnglish = Line.English;
	SaidUntil = float(GetWorld()->GetTimeSeconds()) + 5.f;
	return true;
}

FString ACityGroups::GetWords(bool bItalian) const
{
	if (GetWorld()->GetTimeSeconds() < SaidUntil)
	{
		return FString::Printf(TEXT("\u00AB%s\u00BB"), bItalian ? *SaidItalian : *SaidEnglish);
	}
	return Facing != INDEX_NONE ? FString(bItalian ? TEXT("G: parla") : TEXT("G: talk")) : FString();
}

int32 ACityGroups::CountPlaces(int32 Kind) const
{
	int32 N = 0;
	for (const FSite& Site : Sites)
	{
		N += Kind < 0 || Site.Kind == Kind;
	}
	return N;
}

int32 ACityGroups::CountThere(int32 Kind) const
{
	int32 N = 0;
	for (int32 i = 0; Weather && i < Sites.Num(); ++i)
	{
		N += Kind < 0 || Sites[i].Kind == Kind ? FMath::CountBits64(uint64(Present(i))) : 0; // at the tables: only where they are out, near the player
	}
	return N;
}

int32 ACityGroups::CountShown(int32 Kind) const
{
	int32 N = 0;
	for (const FGuest& Guest : Guests)
	{
		N += Guest.Site != INDEX_NONE && (Kind < 0 || Sites[Guest.Site].Kind == Kind);
	}
	return N;
}

FVector ACityGroups::FindGroup(int32 Kind, int32 Least, FVector Near, FVector& Forward) const
{
	double Best = 1e12;
	FVector At = FVector::ZeroVector;
	for (int32 i = 0; Weather && i < Sites.Num(); ++i)
	{
		const FSite& Site = Sites[i];
		const double Far = FVector::Dist2D(Site.At, Near);
		// a table far from the player is not out yet: any bar that is open will do
		if ((Kind < 0 || Site.Kind == Kind) && Far < Best && (Site.Kind == Table && !Site.bOut ? IsOut(Site) : FMath::CountBits64(uint64(Present(i))) >= Least))
		{
			Best = Far;
			At = Site.At;
			Forward = FRotator(0.f, Site.Yaw, 0.f).Vector();
		}
	}
	return At;
}

float ACityGroups::GetFarthest() const
{
	double Far = 0.0;
	for (const FGuest& Guest : Guests)
	{
		Far = FMath::Max(Far, Guest.Site != INDEX_NONE ? Guest.Off.Size() : 0.0);
	}
	return float(Far);
}
