#include "Racket.h"

#include "City/Texts.h"
#include "City/CityAudio.h"
#include "City/CityPeople.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DeliverySystem.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/PlayerController.h"
#include "OnFootPlayer.h"
#include "PropertySystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogRacket, Log, All);

namespace
{
	constexpr float Half = 90.f, Radius = 26.f, Ground = 5.f; // cm, as in City/CityPeople
	constexpr float SeesAt = 750.f, LosesAt = 4000.f, PunchAt = 115.f; // cm
	constexpr float PunchEvery = 1.2f, PunchHarm = 8.f, RunsAt = 430.f; // seconds, points, cm/s: a running player gets away
	constexpr float ShutFor = 180.f;									// seconds a robbed business earns nothing
	const TCHAR* const GangItalian = TEXT("La banda dei Grissini");
	const TCHAR* const GangEnglish = TEXT("The Breadstick gang");
}

ARacket::ARacket()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void ARacket::BeginPlay()
{
	Super::BeginPlay();
	Wait = Every * 0.5f;
	const int32 Looks[NumThugs] = {7, 5, 0};
	for (int32 i = 0; i < NumThugs; ++i)
	{
		FThug& One = Thugs.AddDefaulted_GetRef();
		One.Capsule = NewObject<UCapsuleComponent>(this);
		One.Capsule->SetupAttachment(Root);
		One.Capsule->SetUsingAbsoluteLocation(true);
		One.Capsule->SetUsingAbsoluteRotation(true);
		One.Capsule->SetMobility(EComponentMobility::Movable);
		One.Capsule->InitCapsuleSize(Radius, Half);
		One.Capsule->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		One.Capsule->SetCollisionObjectType(ECC_Pawn);
		One.Capsule->SetNotifyRigidBodyCollision(true);
		One.Capsule->OnComponentHit.AddDynamic(this, &ARacket::OnThugHit);
		One.Capsule->RegisterComponent();
		if (!One.Body.Build(this, One.Capsule, Looks[i], -Half, 6))
		{
			SetActorTickEnabled(false); // no art yet
			break;
		}
	}
	Show(false);
}

void ARacket::Show(bool bOn)
{
	for (FThug& One : Thugs)
	{
		One.Capsule->SetSimulatePhysics(false);
		One.Capsule->SetVisibility(bOn, true);
		One.Capsule->SetCollisionEnabled(bOn ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
}

int32 ARacket::Tribute() const
{
	return Properties && Properties->GetAll().IsValidIndex(Target) ? FMath::Clamp(Properties->GetAll()[Target].Price / 20, 40, 400) : 0;
}

bool ARacket::Come(int32 Business)
{
	if (IsOn() || !Properties || !Properties->GetAll().IsValidIndex(Business) || !Properties->GetAll()[Business].bMine || Thugs.Num() < NumThugs)
	{
		return false;
	}
	const FVector2D Ring = Properties->GetAll()[Business].P;
	Place = Ring;
	if (ACityPeople* const It = FindSystem<ACityPeople>(GetWorld()))
	{
		It->NearestSidewalk(Ring, 3000.f, Place);
	}
	const FVector2D Along = FVector2D(-(Place - Ring).Y, (Place - Ring).X).GetSafeNormal();
	Show(true);
	for (int32 i = 0; i < NumThugs; ++i)
	{
		FThug& One = Thugs[i];
		One.Post = Place + Along * (105.0 * (i - 1));
		One.Strength = 100.f;
		One.bDown = false;
		const float Yaw = float(FMath::RadiansToDegrees(FMath::Atan2(Ring.Y - Place.Y, Ring.X - Place.X)));
		One.Capsule->SetWorldLocationAndRotation(FVector(One.Post.X, One.Post.Y, Ground + Half), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Target = Last = Business;
	Left = Patience;
	Near = 0.f;
	bNear = bAngry = false;
	Ended = EEnd::None;
	UE_LOG(LogRacket, Log, TEXT("Racket at %s"), *Properties->GetAll()[Business].English);
	return true;
}

void ARacket::End(EEnd How)
{
	Ended = How;
	SayTime = 7.f;
	Prize = 0;
	ADeliverySystem* const Purse = FindSystem<ADeliverySystem>(GetWorld());
	if (How == EEnd::Won)
	{
		Prize = 100 + Tribute();
		if (Purse)
		{
			Purse->Earn(Prize);
		}
	}
	else if (How == EEnd::Paid)
	{
		Prize = Tribute();
		if (Purse)
		{
			Purse->Pay(Prize);
		}
	}
	else
	{
		Prize = Properties->Rob(Target, ShutFor);
	}
	UE_LOG(LogRacket, Log, TEXT("Racket over: %d, %d euros"), int32(How), Prize);
	Target = INDEX_NONE;
	Wait = Every * FMath::FRandRange(0.8f, 1.3f) * (How == EEnd::Won ? 1.6f : 1.f);
	if (How != EEnd::Won)
	{
		Show(false);
	}
}

bool ARacket::Pay()
{
	ADeliverySystem* const Purse = FindSystem<ADeliverySystem>(GetWorld());
	if (!IsOn() || !bNear || bAngry || !Purse || Purse->GetMoney() < Tribute())
	{
		return false;
	}
	End(EEnd::Paid);
	return true;
}

bool ARacket::Strike(const UPrimitiveComponent* Which, const FVector& Push, float Damage)
{
	for (FThug& One : Thugs)
	{
		if (One.Capsule.Get() != Which || One.bDown || !IsOn())
		{
			continue;
		}
		bAngry = true;
		One.Strength -= Damage;
		One.SincePunch = 0.f; // it takes their breath away
		if (One.Strength <= 0.f)
		{
			One.bDown = true;
			One.Capsule->SetSimulatePhysics(true);
			One.Capsule->SetMassOverrideInKg(NAME_None, 70.f);
			One.Capsule->SetPhysicsLinearVelocity(Push);
			if (!Thugs.ContainsByPredicate([](const FThug& T) { return !T.bDown; }))
			{
				End(EEnd::Won);
			}
		}
		return true;
	}
	return false;
}

void ARacket::OnThugHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	if (OtherActor && OtherActor != this && OtherActor->GetVelocity().Size() > 250.f && !OtherActor->IsA(AOnFootPlayer::StaticClass()))
	{
		Strike(HitComponent, OtherActor->GetVelocity() * 0.8f + FVector(0.f, 0.f, 150.f), 100.f); // run over
	}
}

int32 ARacket::CountThugs(FVector& Nearest) const
{
	int32 Count = 0;
	double Least = 1e12;
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const FVector At = Controller && Controller->GetPawn() ? Controller->GetPawn()->GetActorLocation() : FVector::ZeroVector;
	for (const FThug& One : Thugs)
	{
		if (IsOn() && !One.bDown)
		{
			++Count;
			if (const double D = FVector::Dist(At, One.Capsule->GetComponentLocation()); D < Least)
			{
				Least = D;
				Nearest = One.Capsule->GetComponentLocation();
			}
		}
	}
	return Count;
}

void ARacket::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SayTime = FMath::Max(0.f, SayTime - DeltaSeconds);
	if (!Properties)
	{
		Properties = FindSystem<APropertySystem>(GetWorld());
		return;
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	if (!IsOn())
	{
		if (Ended == EEnd::Won && Thugs.Num() && FVector::Dist2D(At, Thugs[0].Capsule->GetComponentLocation()) > 5000.0)
		{
			Ended = EEnd::None;
			Show(false);
		}
		if ((Wait -= DeltaSeconds) <= 0.f)
		{
			Wait = 30.f;
			// at one of the player's, not the same as last time, not while the player is right there
			TArray<int32> Mine;
			for (int32 i = 0; i < Properties->GetAll().Num(); ++i)
			{
				const FBusiness& One = Properties->GetAll()[i];
				if (One.bMine && One.Shut <= 0.f && FVector2D::Distance(One.P, FVector2D(At)) > 8000.0)
				{
					Mine.Add(i);
				}
			}
			if (Mine.Num() > 1)
			{
				Mine.Remove(Last);
			}
			if (Mine.Num())
			{
				Come(Mine[FMath::RandHelper(Mine.Num())]);
			}
		}
		return;
	}

	AOnFootPlayer* Person = Cast<AOnFootPlayer>(Pawn);
	const double Away = FVector2D::Distance(FVector2D(At), Place);
	if (Person && Person->HasFainted() && bAngry)
	{
		End(EEnd::Lost);
		return;
	}
	bNear = Person && Away < SeesAt;
	if (!bAngry)
	{
		Left -= DeltaSeconds;
		Near = bNear ? Near + DeltaSeconds : 0.f;
		if (Left <= 0.f)
		{
			End(EEnd::Lost);
			return;
		}
		if (Near > 14.f)
		{
			bAngry = true; // neither money nor an answer
		}
	}
	else if (Away > LosesAt)
	{
		bAngry = false;
	}
	for (int32 i = 0; i < Thugs.Num(); ++i)
	{
		FThug& One = Thugs[i];
		if (One.bDown)
		{
			continue;
		}
		One.SincePunch += DeltaSeconds;
		const FVector Spot = One.Capsule->GetComponentLocation();
		const bool bChase = bAngry && Person;
		// round the player, not all on the same point
		const float Angle = 2.1f * i;
		const FVector2D Goal = bChase ? FVector2D(At) + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 80.0 : One.Post;
		const FVector2D To = Goal - FVector2D(Spot);
		const double Reach = FVector2D::Distance(FVector2D(At), FVector2D(Spot));
		const bool bGoes = To.Size() > 25.0 && !(bChase && Reach < PunchAt * 0.85) && One.SincePunch > 0.35f;
		FVector2D Face = bNear || bChase ? FVector2D(At) - FVector2D(Spot) : To.Size() > 25.0 ? To : FVector2D(One.Capsule->GetForwardVector());
		if (bGoes)
		{
			const double Step = FMath::Min(To.Size(), double(bChase ? RunsAt : 150.f) * DeltaSeconds);
			const FVector Move(To.GetSafeNormal() * Step, 0.0);
			FHitResult Hit;
			One.Capsule->MoveComponent(Move, One.Capsule->GetComponentQuat(), true, &Hit);
			if (Hit.bBlockingHit)
			{
				const FVector Slide = FVector::VectorPlaneProject(Move * (1.f - Hit.Time), Hit.Normal);
				One.Capsule->MoveComponent(FVector(Slide.X, Slide.Y, 0.0), One.Capsule->GetComponentQuat(), true);
			}
			One.Walked += float(Step) * (bChase ? 0.62f : 1.f);
		}
		const float Before = float(One.Capsule->GetComponentRotation().Yaw);
		const float Turn = FMath::FindDeltaAngleDegrees(Before, float(FMath::RadiansToDegrees(FMath::Atan2(Face.Y, Face.X))));
		One.Capsule->SetWorldRotation(FRotator(0.f, Before + FMath::Clamp(Turn, -400.f * DeltaSeconds, 400.f * DeltaSeconds), 0.f));
		One.Body.Swing(One.Walked, bGoes ? (bChase ? 1.6f : 1.f) : 0.f);
		if (bChase)
		{
			// fists up; the blow goes forwards and comes back
			const float Blow = One.SincePunch < 0.35f ? FMath::Sin(One.SincePunch / 0.35f * PI) : 0.f;
			One.Body.Reach(FWalkingBody::RightArm, 28.f + 30.f * Blow, 6.f - 6.f * Blow);
			One.Body.Reach(FWalkingBody::LeftArm, 30.f, 4.f);
			if (Reach < PunchAt && One.SincePunch > PunchEvery && !Person->HasFainted() && FMath::Abs(At.Z - Spot.Z) < 150.0)
			{
				One.SincePunch = 0.f;
				Person->Harm(PunchHarm, FVector(Face.GetSafeNormal() * 120.0, 0.0));
				if (ACityAudio* const It = FindSystem<ACityAudio>(GetWorld()))
				{
					It->Thump(0.2f);
				}
			}
		}
		else if (i == 1 && bNear)
		{
			One.Body.Reach(FWalkingBody::RightArm, 42.f, 22.f + 3.f * FMath::Sin(Near * 4.f)); // the open hand: money
		}
		else
		{
			One.Body.Reach(FWalkingBody::RightArm, 20.f, 26.f); // arms folded, more or less
			One.Body.Reach(FWalkingBody::LeftArm, 22.f, 22.f);
		}
	}
}

FString ARacket::GetWords(bool bItalian) const
{
	const TCHAR* Gang = bItalian ? GangItalian : GangEnglish;
	if (IsOn())
	{
		const FBusiness& One = Properties->GetAll()[Target];
		const TCHAR* Name = bItalian ? *One.Italian : *One.English;
		if (bAngry)
		{
			return Texts::DefendYourself(bItalian);
		}
		if (bNear)
		{
			return bItalian ? FString::Printf(TEXT("\u00ABBel posto. Sarebbe un peccato...\u00BB   B: paga  \u20AC %d   oppure mandali via"), Tribute())
							: FString::Printf(TEXT("\u00ABNice place. It would be a shame...\u00BB   B: pay  \u20AC %d   or send them away"), Tribute());
		}
		const int32 Seconds = FMath::CeilToInt(Left);
		return bItalian ? FString::Printf(TEXT("%s vuole il pizzo: %s, %s  %d:%02d"), Gang, Name, *One.Street, Seconds / 60, Seconds % 60)
						: FString::Printf(TEXT("%s wants protection money: %s, %s  %d:%02d"), Gang, Name, *One.Street, Seconds / 60, Seconds % 60);
	}
	if (SayTime > 0.f && Ended != EEnd::None)
	{
		switch (Ended)
		{
		case EEnd::Won:
			return bItalian ? FString::Printf(TEXT("%s se ne va. Il quartiere ringrazia  +\u20AC %d"), Gang, Prize) : FString::Printf(TEXT("%s runs off. The district says thank you  +\u20AC %d"), Gang, Prize);
		case EEnd::Paid:
			return bItalian ? FString::Printf(TEXT("Pagato  -\u20AC %d. Torneranno"), Prize) : FString::Printf(TEXT("Paid  -\u20AC %d. They will be back"), Prize);
		default:
			return bItalian ? FString::Printf(TEXT("%s ha svuotato la cassa  -\u20AC %d: chiuso per tre minuti"), Gang, Prize) : FString::Printf(TEXT("%s emptied the till  -\u20AC %d: shut for three minutes"), Gang, Prize);
		}
	}
	return FString();
}
