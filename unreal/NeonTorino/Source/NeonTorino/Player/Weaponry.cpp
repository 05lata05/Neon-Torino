#include "Weaponry.h"

#include "Racket.h"

#include "City/CityAudio.h"
#include "City/CityPeople.h"
#include "City/CityGroups.h"
#include "City/RoomPeople.h"
#include "City/SantaRitaData.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "LightRing.h"
#include "NeonTorinoPlayerController.h"
#include "Player/DeliverySystem.h"
#include "Player/OnFootPlayer.h"
#include "Transit/CityTraffic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogWeaponry, Log, All);

namespace
{
	const TCHAR* const WeaponSlot = TEXT("NeonTorinoWeapons");
	constexpr double ShopEast = -330, ShopSouth = 260; // metres: the nearest stretch of street is used
	constexpr float ShopRadius = 260.f;                // cm

	struct FKind
	{
		const TCHAR* It;
		const TCHAR* En;
		const TCHAR* Model;
		int32 Price;
		int32 Pack, PackPrice; // ammunition: how many at a time (also given with the weapon) and their price
		float Damage;          // of 100, for each pellet
		int32 Pellets;
		float Spread; // degrees, half of it when aiming
		float Wait;   // seconds between one and the next
		float Reach;  // cm
		float Dent;   // m/s, as for a crash (Player/CarDents)
		float Impulse;
	};
	const FKind Kinds[] = {
		{TEXT("Pugni"), TEXT("Fists"), nullptr, 0, 0, 0, 50.f, 1, 0.f, 0.42f, 125.f, 0.4f, 4000.f},
		{TEXT("Mazza"), TEXT("Bat"), TEXT("SM_Weapon_Bat"), 150, 0, 0, 100.f, 1, 0.f, 0.65f, 175.f, 3.5f, 12000.f},
		{TEXT("Pistola"), TEXT("Pistol"), TEXT("SM_Weapon_Pistol"), 900, 24, 80, 60.f, 1, 1.6f, 0.28f, 12000.f, 1.2f, 6000.f},
		{TEXT("Fucile a pompa"), TEXT("Shotgun"), TEXT("SM_Weapon_Shotgun"), 2200, 12, 120, 25.f, 8, 5.f, 0.95f, 4500.f, 1.6f, 5000.f},
	};
	static_assert(UE_ARRAY_COUNT(Kinds) == int32(EWeapon::Num));
	constexpr int32 VestPrice = 400, MaxAmmo = 240, MaxHoles = 80, NumTracers = 10;
	constexpr float ShotHeard = 4500.f, BlowSeen = 1000.f; // cm: who is nearer runs away
	const FVector Hand(1.f, 0.f, -FWalkingBody::HandAt);   // cm from the elbow, arm hanging
	constexpr float StrikeAt = 0.13f;                      // seconds from the start of a blow until it lands

	// where weapons stay in the pocket: the real places of art/placements.json. Metres east, metres south, radius
	const double Quiet[][3] = {{-2, 41, 45}, {250, 532, 150}, {422, 554, 80}, {40, 800, 110}, {-52, 969, 45}, {-765, 331, 130}, {97, 1171, 60}, {-818, 754, 70},
		{-543, 765, 14}, {315, 1000, 120}, {461, 760, 50}, {-760, 95, 50}, {256, 768, 60}, {312, 1174, 30}, {471, 686, 45}, {-812, -205, 45}, {-880, 20, 60},
		{918, 937, 110}, {560, 110, 220},
		{848, 1491, 70}, {785, 1647, 70}, {815, 1568, 60}, {922, 1610, 60}, {1572, 1328, 70}, {1532, 1430, 70}, {1492, 1533, 70}, {1452, 1635, 70}, {1411, 1738, 70}, {1371, 1840, 70}};

	// the turn of the shoulder and the bend of the elbow that bring the hand to a point: cm in front of the shoulder and
	// below it, the whole raised by some degrees and turned to the side
	FRotator ReachFor(float Front, float Below, float Raised, float Side, float& Bend)
	{
		const float A = FWalkingBody::UpperArm, B = FWalkingBody::HandAt;
		const float Far = FMath::Clamp(FMath::Sqrt(Front * Front + Below * Below), 12.f, A + B - 0.5f);
		const float Elbow = FMath::Acos((A * A + B * B - Far * Far) / (2.f * A * B)); // inside the elbow
		const float Shoulder = FMath::Acos((A * A + Far * Far - B * B) / (2.f * A * Far));
		Bend = 180.f - FMath::RadiansToDegrees(Elbow);
		return FRotator(FMath::RadiansToDegrees(FMath::Atan2(Front, Below) - Shoulder) + Raised, Side, 0.f);
	}
}

AWeaponry::AWeaponry()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> RoundFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Ring = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Ring"));
	RootComponent = Ring;
	Holes = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Holes"));
	Holes->SetupAttachment(Ring);
	Holes->SetUsingAbsoluteLocation(true);
	for (UInstancedStaticMeshComponent* One : {Ring.Get(), Holes.Get()})
	{
		One->SetMobility(EComponentMobility::Movable);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetCastShadow(false);
	}
	Ring->SetStaticMesh(CubeFinder.Object);
	Ring->SetVisibility(false);
	Holes->SetStaticMesh(RoundFinder.Object);
	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Ring);
	Flash->SetUsingAbsoluteLocation(true);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetLightColor(FLinearColor(1.f, 0.7f, 0.35f));
	Flash->SetAttenuationRadius(900.f);
	Flash->SetCastShadows(false);
	Flash->SetVisibility(false);
	for (int32 i = 0; i < NumTracers; ++i)
	{
		UStaticMeshComponent* One = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Tracer%d"), i));
		One->SetupAttachment(Ring);
		One->SetUsingAbsoluteLocation(true);
		One->SetUsingAbsoluteRotation(true);
		One->SetMobility(EComponentMobility::Movable);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetCastShadow(false);
		One->SetStaticMesh(CubeFinder.Object);
		One->SetVisibility(false);
		Tracers.Add(One);
		TracerLeft.Add(0.f);
	}
}

void AWeaponry::BeginPlay()
{
	Super::BeginPlay();
	for (const FKind& Kind : Kinds)
	{
		Models.Add(Kind.Model ? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Art/Weapons/%s.%s"), Kind.Model, Kind.Model), nullptr, LOAD_NoWarn | LOAD_Quiet) : nullptr);
	}
	Models.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Weapons/SM_Weapon_Vest.SM_Weapon_Vest"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	for (UStaticMeshComponent* One : Tracers)
	{
		One->SetMaterial(0, LightRing::Light(this, FLinearColor(1.f, 0.85f, 0.5f), 0.f));
	}
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
	{
		UMaterialInstanceDynamic* Dark = UMaterialInstanceDynamic::Create(Base, this);
		Dark->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.015f, 0.014f, 0.013f));
		Holes->SetMaterial(0, Dark);
	}
	for (TActorIterator<ACityPeople> It(GetWorld()); It; ++It)
	{
		People = *It;
	}
	for (TActorIterator<ACityTraffic> It(GetWorld()); It; ++It)
	{
		Traffic = *It;
	}
	for (TActorIterator<ADeliverySystem> It(GetWorld()); It; ++It)
	{
		Purse = *It;
	}
	FSantaRitaData Data;
	FString Street;
	float Yaw = 0.f;
	if (Data.Load(GetWorld()) && Data.StreetNear(ShopEast, ShopSouth, 35.0, Place, Yaw, Street))
	{
		if (People)
		{
			People->NearestSidewalk(Place, 4000.f, Place); // customers come on foot
		}
		SetActorLocation(FVector(Place.X, Place.Y, 17.f));
		LightRing::Build(*Ring, ShopRadius * 0.8f);
		Ring->SetMaterial(0, LightRing::Light(this, Colour(), 0.f));
		Ring->SetVisibility(true);
	}
	const UNeonTorinoWeapons* Saved = Cast<UNeonTorinoWeapons>(UGameplayStatics::LoadGameFromSlot(WeaponSlot, 0));
	for (int32 i = 1; Saved && i < int32(EWeapon::Num); ++i)
	{
		bOwned[i] = Saved->Owned.Contains(i);
		Ammo[i] = Saved->Ammo.IsValidIndex(i) ? Saved->Ammo[i] : 0;
	}
	if (ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(GetWorld()->GetFirstPlayerController()); Mind && Saved)
	{
		Mind->Armour = Saved->Armour;
	}
	UE_LOG(LogWeaponry, Log, TEXT("Gun shop in %s"), *Street);
}

void AWeaponry::Save() const
{
	if (UNeonTorinoWeapons* Saved = Cast<UNeonTorinoWeapons>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoWeapons::StaticClass())))
	{
		for (int32 i = 0; i < int32(EWeapon::Num); ++i)
		{
			Saved->Ammo.Add(Ammo[i]);
			if (bOwned[i])
			{
				Saved->Owned.Add(i);
			}
		}
		const ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(GetWorld()->GetFirstPlayerController());
		Saved->Armour = Mind ? Mind->Armour : 0.f;
		UGameplayStatics::SaveGameToSlot(Saved, WeaponSlot, 0);
	}
}

AOnFootPlayer* AWeaponry::GetMan() const
{
	const APlayerController* Who = GetWorld()->GetFirstPlayerController();
	AOnFootPlayer* Pawn = Who ? Cast<AOnFootPlayer>(Who->GetPawn()) : nullptr;
	return Pawn && !Pawn->HasFainted() ? Pawn : nullptr;
}

FString AWeaponry::GetName(bool bItalian) const
{
	return bItalian ? Kinds[Now].It : Kinds[Now].En;
}

void AWeaponry::GetOffers(bool bItalian, TArray<FString>& Out) const
{
	Out.Add(bItalian ? TEXT("Armeria del Gianduiotto") : TEXT("Gianduiotto gun shop"));
	const TCHAR* const Mine = bItalian ? TEXT("(ce l'hai)") : TEXT("(yours)");
	for (int32 i = 1; i < int32(EWeapon::Num); ++i)
	{
		const FString Name = bItalian ? Kinds[i].It : Kinds[i].En;
		Out.Add(bOwned[i] ? FString::Printf(TEXT("%d: %s %s"), i, *Name, Mine) : FString::Printf(TEXT("%d: %s   \u20AC %d"), i, *Name, Kinds[i].Price));
	}
	const FKind& Gun = Kinds[IsGun() ? Now : int32(EWeapon::Pistol)];
	Out.Add(FString::Printf(TEXT("4: %s %s x%d   \u20AC %d"), bItalian ? TEXT("Colpi per") : TEXT("Ammunition,"), *FString(bItalian ? Gun.It : Gun.En).ToLower(), Gun.Pack, Gun.PackPrice));
	Out.Add(FString::Printf(TEXT("5: %s   \u20AC %d"), bItalian ? TEXT("Giubbotto antiproiettile") : TEXT("Armoured vest"), VestPrice));
}

bool AWeaponry::Buy(int32 Item)
{
	ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(GetWorld()->GetFirstPlayerController());
	if (!bHere || !Purse || !Mind || Item < 0 || Item >= Items)
	{
		return false;
	}
	const int32 Weapon = Item < 3 ? Item + 1 : IsGun() ? Now : int32(EWeapon::Pistol);
	const int32 Price = Item < 3 ? Kinds[Weapon].Price : Item == 3 ? Kinds[Weapon].PackPrice : VestPrice;
	const bool bNoNeed = Item < 3 ? bOwned[Weapon] : Item == 3 ? !bOwned[Weapon] || Ammo[Weapon] >= MaxAmmo : Mind->Armour >= 100.f;
	if (bNoNeed || Purse->GetMoney() < Price)
	{
		return false;
	}
	Purse->Pay(Price);
	if (Item < 3)
	{
		bOwned[Weapon] = true;
		Now = Weapon;
	}
	if (Item < 4)
	{
		Ammo[Weapon] = FMath::Min(MaxAmmo, Ammo[Weapon] + Kinds[Weapon].Pack);
	}
	else
	{
		Mind->Armour = 100.f;
	}
	Save();
	UE_LOG(LogWeaponry, Log, TEXT("Bought item %d for %d euros"), Item + 1, Price);
	return true;
}

void AWeaponry::Choose(int32 Weapon)
{
	if (Weapon >= 0 && Weapon < int32(EWeapon::Num) && bOwned[Weapon] && !bToStrike)
	{
		Now = Weapon;
	}
}

void AWeaponry::Keys(APlayerController* Who)
{
	if (!GetMan())
	{
		return;
	}
	if (const bool bDown = Who->IsInputKeyDown(EKeys::RightMouseButton); bDown != bButton)
	{
		bAiming = bButton = bDown;
	}
	const int32 Turn = (Who->WasInputKeyJustPressed(EKeys::Q) || Who->WasInputKeyJustPressed(EKeys::MouseScrollDown) ? 1 : 0) - (Who->WasInputKeyJustPressed(EKeys::MouseScrollUp) ? 1 : 0);
	if (Turn != 0)
	{
		constexpr int32 Num = int32(EWeapon::Num);
		int32 Next = Now;
		do
		{
			Next = (Next + Turn + Num) % Num;
		} while (!bOwned[Next]);
		Choose(Next);
	}
	if (Who->WasInputKeyJustPressed(EKeys::LeftMouseButton))
	{
		Attack();
	}
	static const FKey Numbers[Items] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five};
	for (int32 i = 0; i < Items; ++i)
	{
		if (Who->WasInputKeyJustPressed(Numbers[i]))
		{
			Buy(i);
		}
	}
}

bool AWeaponry::IsAllowed(const AOnFootPlayer& Who) const
{
	const FVector At = Who.GetActorLocation();
	for (const double(&One)[3] : Quiet)
	{
		if (FVector2D::Distance(FVector2D(At) / 100.0, FVector2D(One[0], One[1])) < One[2])
		{
			return false;
		}
	}
	FHitResult Roof;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(WeaponRoof), false, &Who);
	FVector From = At;
	const FVector Sky = At + FVector(0.f, 0.f, 4000.f);
	for (int32 i = 0; i < 4 && GetWorld()->LineTraceSingleByChannel(Roof, From, Sky, ECC_Visibility, Params); ++i)
	{
		const UStaticMeshComponent* What = Cast<UStaticMeshComponent>(Roof.GetComponent());
		if (!What || !What->GetStaticMesh() || !What->GetStaticMesh()->GetName().Contains(TEXT("Tree")))
		{
			return false;
		}
		From = Roof.ImpactPoint + FVector(0.f, 0.f, 50.f); // a tree is no roof
	}
	return true;
}

bool AWeaponry::Attack()
{
	AOnFootPlayer* Who = GetMan();
	if (!Who || Who->IsRiding() || bToStrike || SinceAttack < Kinds[Now].Wait)
	{
		return false;
	}
	const TActorIterator<ARoomPeople> Rooms(GetWorld());
	const TActorIterator<ACityGroups> Groups(GetWorld());
	if (!IsAllowed(*Who) || (Rooms && Rooms->IsInside()) || (Groups && Groups->IsNearPupils())) // schools and offices
	{
		SayNo = 2.5f;
		return false;
	}
	if (IsGun() && Ammo[Now] <= 0)
	{
		return false;
	}
	SinceAttack = 0.f;
	Who->FaceFor = 0.7f;
	if (IsGun())
	{
		--Ammo[Now];
		Shoot(*Who);
	}
	else
	{
		bToStrike = true;
		bLeftFist = !bLeftFist;
	}
	return true;
}

void AWeaponry::Heat(int32 AtLeast)
{
	if (Traffic && Traffic->GetWanted() < AtLeast)
	{
		Traffic->AddHeat(AtLeast);
	}
}

void AWeaponry::Meet(const FHitResult& Hit, const FVector& Way, float Damage, float Dent, float Impulse)
{
	UPrimitiveComponent* What = Hit.GetComponent();
	if (!What)
	{
		return;
	}
	if (People && Hit.GetActor() == People)
	{
		if (People->Strike(What, Way * (IsGun() ? 260.f : 330.f) + FVector(0.f, 0.f, 120.f), Damage))
		{
			Heat(IsGun() ? 2 : 1);
		}
		return;
	}
	if (ARacket* Gang = Cast<ARacket>(Hit.GetActor()))
	{
		Gang->Strike(What, Way * 300.f + FVector(0.f, 0.f, 120.f), Damage);
		return;
	}
	if (Traffic && Hit.GetActor() == Traffic && Traffic->Strike(What, Hit.ImpactPoint, Way, Dent, Damage * 0.3f))
	{
		return;
	}
	if (What->IsSimulatingPhysics(Hit.BoneName))
	{
		What->AddImpulseAtLocation(Way * Impulse, Hit.ImpactPoint, Hit.BoneName);
		return;
	}
	if (IsGun() && What->Mobility != EComponentMobility::Movable)
	{
		const FTransform At(FRotationMatrix::MakeFromZ(Hit.ImpactNormal).ToQuat(), Hit.ImpactPoint, FVector(0.028f, 0.028f, 0.004f));
		if (Holes->GetInstanceCount() < MaxHoles)
		{
			Holes->AddInstance(At, true);
		}
		else
		{
			Holes->UpdateInstanceTransform(NextHole, At, true, true, true);
			NextHole = (NextHole + 1) % MaxHoles;
		}
	}
}

void AWeaponry::Strike(AOnFootPlayer& Who)
{
	const FKind& Kind = Kinds[Now];
	const FVector Way = FRotator(0.f, Who.GetControlRotation().Yaw, 0.f).Vector(), From = Who.GetActorLocation() + FVector(0.f, 0.f, 35.f);
	FCollisionObjectQueryParams Types(ECC_Pawn);
	Types.AddObjectTypesToQuery(ECC_Vehicle);
	Types.AddObjectTypesToQuery(ECC_PhysicsBody);
	Types.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(WeaponBlow), false, &Who);
	FHitResult Hit;
	if (GetWorld()->SweepSingleByObjectType(Hit, From, From + Way * (Kind.Reach - 35.f), FQuat::Identity, Types, FCollisionShape::MakeSphere(35.f), Params))
	{
		Meet(Hit, Way, Kind.Damage, Kind.Dent, Kind.Impulse);
		for (TActorIterator<ACityAudio> It(GetWorld()); It; ++It)
		{
			It->Thump(Now == int32(EWeapon::Bat) ? 0.4f : 0.2f);
		}
		if (People)
		{
			People->Scare(Who.GetActorLocation(), BlowSeen);
		}
	}
}

void AWeaponry::Shoot(AOnFootPlayer& Who)
{
	const FKind& Kind = Kinds[Now];
	const APlayerController* Mind = Cast<APlayerController>(Who.GetController());
	FVector Eye;
	FRotator Look;
	Mind->GetPlayerViewPoint(Eye, Look);
	const FVector Chest = Who.GetActorLocation() + FVector(0.f, 0.f, 50.f);
	const FVector Muzzle = Chest + Look.Vector() * 95.f + FRotator(0.f, Look.Yaw + 90.f, 0.f).Vector() * 22.f;
	Eye += Look.Vector() * FMath::Max(0.0, FVector::DotProduct(Chest - Eye, Look.Vector())); // nothing behind the player counts
	// simple shapes: the leaves of a tree stop nothing
	FCollisionQueryParams Params(SCENE_QUERY_STAT(WeaponShot), false, &Who);
	for (int32 i = 0; i < Kind.Pellets; ++i)
	{
		const FVector Way = FMath::VRandCone(Look.Vector(), FMath::DegreesToRadians(Kind.Spread * (bAiming ? 0.35f : 1.f)));
		const FVector To = Eye + Way * Kind.Reach;
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Eye, To, ECC_Visibility, Params);
		if (bHit)
		{
			Meet(Hit, Way, Kind.Damage, Kind.Dent, Kind.Impulse);
		}
		if (i % 2 == 0)
		{
			Trace(Muzzle, bHit ? Hit.ImpactPoint : To);
		}
	}
	for (TActorIterator<ACityAudio> It(GetWorld()); It; ++It)
	{
		It->Shot(Now == int32(EWeapon::Shotgun) ? 1.f : 0.7f);
	}
	Who.AddControllerPitchInput(Now == int32(EWeapon::Shotgun) ? -1.2f : -0.35f); // the kick
	if (People)
	{
		People->Scare(Who.GetActorLocation(), ShotHeard);
	}
	for (TActorIterator<ACityGroups> It(GetWorld()); It; ++It)
	{
		It->Scare(Who.GetActorLocation(), ShotHeard);
	}
	Heat(1);
}

void AWeaponry::Trace(const FVector& From, const FVector& To)
{
	const FVector Way = To - From;
	const float Length = float(Way.Size());
	UStaticMeshComponent* One = Tracers[NextTracer];
	One->SetWorldTransform(FTransform(Way.ToOrientationQuat(), (From + To) / 2, FVector(Length / 100.f, 0.005f, 0.005f)));
	One->SetVisibility(true);
	TracerLeft[NextTracer] = 0.05f;
	NextTracer = (NextTracer + 1) % Tracers.Num();
	Flash->SetWorldLocation(From);
	Flash->SetIntensity(9000.f);
	Flash->SetVisibility(true);
	FlashLeft = 0.05f;
}

void AWeaponry::Police(AOnFootPlayer& Who)
{
	FVector Car;
	const FVector At = Who.GetActorLocation();
	NextPoliceShot = FMath::FRandRange(0.7f, 1.3f);
	if (!Traffic || Traffic->GetWanted() < 3 || !Traffic->GetNearestPolice(At, Car) || FVector::Distance(At, Car) > 4000.0)
	{
		return;
	}
	Car.Z += 160.f; // above the roof
	FHitResult Wall;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(PoliceShot), true, &Who);
	Params.AddIgnoredActor(Traffic);
	if (GetWorld()->LineTraceSingleByChannel(Wall, Car, At, ECC_Visibility, Params))
	{
		return; // out of their sight
	}
	const float Far = float(FVector::Distance(At, Car)) / 4000.f;
	const bool bHit = FMath::FRand() < 0.6f - 0.35f * Far - (Who.GetVelocity().Size2D() > 350.0 ? 0.2f : 0.f);
	Trace(Car, bHit ? At : At + FVector(FMath::FRandRange(-120.f, 120.f), FMath::FRandRange(-120.f, 120.f), 60.f));
	for (TActorIterator<ACityAudio> It(GetWorld()); It; ++It)
	{
		It->Shot(0.55f * (1.f - 0.6f * Far));
	}
	if (bHit)
	{
		Who.Harm(14.f, FVector::ZeroVector, true);
	}
}

void AWeaponry::Dress(AOnFootPlayer& Who)
{
	Man = &Who;
	SinceAttack = 100.f;
	bToStrike = false;
	auto Hang = [&Who](USceneComponent* On)
	{
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(&Who);
		One->SetupAttachment(On);
		One->SetMobility(EComponentMobility::Movable);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->RegisterComponent();
		return One;
	};
	Held = Vest = nullptr;
	if (Who.GetBody().Lower.Num() == 4)
	{
		Held = Hang(Who.GetBody().Lower[FWalkingBody::RightArm]);
		Held->SetRelativeLocation(Hand);
		Vest = Hang(Who.GetBody().Trunk);
		Vest->SetStaticMesh(Models.Last());
	}
}

void AWeaponry::Pose(AOnFootPlayer& Who)
{
	const EWeapon Weapon = EWeapon(Now);
	const float Kick = FMath::Max(0.f, 1.f - SinceAttack / 0.2f);
	const float Up = float(FRotator::NormalizeAxis(Who.GetControlRotation().Pitch));
	const bool bReady = bAiming || SinceAttack < 0.7f;
	Who.bAim = bAiming && IsGun();
	Who.FaceFor = bAiming ? FMath::Max(Who.FaceFor, 0.1f) : Who.FaceFor;
	Who.bRaise[0] = Who.bRaise[1] = false;
	FRotator& Right = Who.Raise[0];
	FRotator& Left = Who.Raise[1];
	Who.Bend[0] = Who.Bend[1] = 0.f;
	float Turn = 0.f; // of the weapon in the hand
	if (Weapon == EWeapon::Pistol)
	{
		// both hands in front of the eyes
		const float Raised = Up + 14.f * Kick;
		Who.bRaise[0] = Who.bRaise[1] = bReady;
		Right = ReachFor(52.f, -4.f, Raised, -17.f, Who.Bend[0]);
		Left = ReachFor(51.f, -1.f, Raised, 20.f, Who.Bend[1]);
		Turn = bReady ? Raised - float(Right.Pitch) - Who.Bend[0] : -90.f;
	}
	else if (Weapon == EWeapon::Shotgun)
	{
		// at the shoulder, or low in front of the body with the barrel up to the left
		const float Raised = bReady ? Up + 9.f * Kick : 0.f;
		Who.bRaise[0] = Who.bRaise[1] = true;
		Right = ReachFor(bReady ? 30.f : 14.f, bReady ? 10.f : 42.f, Raised, -8.f, Who.Bend[0]);
		Left = ReachFor(bReady ? 55.f : 42.f, bReady ? 12.f : 34.f, Raised, 27.f, Who.Bend[1]);
		Turn = (bReady ? Raised : 14.f) - float(Right.Pitch) - Who.Bend[0];
	}
	else if (Weapon == EWeapon::Bat)
	{
		// from over the shoulder down to the front
		const float K = FMath::Clamp(SinceAttack / 0.22f, 0.f, 1.f), Back = FMath::Clamp((SinceAttack - 0.3f) / 0.3f, 0.f, 1.f);
		Who.bRaise[0] = SinceAttack < 0.6f || bAiming;
		Right = FRotator(SinceAttack < 0.6f ? FMath::Lerp(FMath::Lerp(120.f, 48.f, K), 15.f, Back) : 15.f, -15.f * K * (1.f - Back), 0.f);
		Who.Bend[0] = SinceAttack < 0.6f ? FMath::Lerp(FMath::Lerp(75.f, 8.f, K), 25.f, Back) : 25.f;
		Turn = SinceAttack < 0.6f ? FMath::Lerp(FMath::Lerp(20.f, -40.f, K), 45.f, Back) : 45.f;
	}
	else
	{
		// a straight punch, one arm and then the other; the guard while aiming
		const float K = SinceAttack < 0.3f ? FMath::Sin(PI * SinceAttack / 0.3f) : 0.f;
		const float KRight = bLeftFist ? 0.f : K, KLeft = bLeftFist ? K : 0.f;
		Who.bRaise[0] = Who.bRaise[1] = SinceAttack < 0.3f || bAiming;
		Right = ReachFor(FMath::Lerp(27.f, 61.f, KRight), FMath::Lerp(6.f, -2.f, KRight), 0.f, -16.f, Who.Bend[0]);
		Left = ReachFor(FMath::Lerp(31.f, 61.f, KLeft), FMath::Lerp(5.f, -2.f, KLeft), 0.f, 16.f, Who.Bend[1]);
	}
	if (Held)
	{
		Held->SetStaticMesh(Models[Now]);
		const FRotator Way(Turn, 0.f, 0.f);
		Held->SetRelativeLocationAndRotation(Hand, Way);
	}
	if (Vest)
	{
		const ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(Who.GetController());
		Vest->SetVisibility(Mind && Mind->Armour > 0.f);
	}
}

void AWeaponry::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SayNo = FMath::Max(0.f, SayNo - DeltaSeconds);
	SinceAttack += DeltaSeconds;
	if (FlashLeft > 0.f && (FlashLeft -= DeltaSeconds) <= 0.f)
	{
		Flash->SetVisibility(false);
	}
	for (int32 i = 0; i < Tracers.Num(); ++i)
	{
		if (TracerLeft[i] > 0.f && (TracerLeft[i] -= DeltaSeconds) <= 0.f)
		{
			Tracers[i]->SetVisibility(false);
		}
	}
	AOnFootPlayer* Who = GetMan();
	bHere = Who && FVector2D::Distance(FVector2D(Who->GetActorLocation()), Place) < ShopRadius;
	if (!Who)
	{
		bAiming = bToStrike = false;
		return;
	}
	if (Man != Who)
	{
		Dress(*Who);
	}
	if (bToStrike && SinceAttack >= StrikeAt)
	{
		bToStrike = false;
		Strike(*Who);
	}
	if ((NextPoliceShot -= DeltaSeconds) <= 0.f)
	{
		Police(*Who);
	}
	Pose(*Who);
}
