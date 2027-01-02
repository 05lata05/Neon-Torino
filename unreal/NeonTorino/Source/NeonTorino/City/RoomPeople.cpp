#include "RoomPeople.h"

#include "CityCalendar.h"
#include "CityWeather.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "SantaRitaData.h"

DEFINE_LOG_CATEGORY_STATIC(LogRoomPeople, Log, All);

namespace
{
	// WHO and the stages of art/tools/rooms.py, in the same order
	enum ERole
	{
		Nobody,
		Pupil,
		Teacher, // sitting at the desk
		Stands,	 // the same teacher, by the board
		Reader,
		Clerk,
		Visitor,
		Eater,
		Child,
		Laboratory
	};
	enum EStage
	{
		Nursery,
		Primary,
		Middle,
		High,
		Adults
	};
	constexpr double Cell = 1000.0, Reach = 2800.0; // cm
	constexpr int32 NumYoung = 74, MostYoung = 68;	// the first bodies can be pupils; how many pupils at once
	const int32 YoungLooks[] = {1, 2, 4, 5, 7}, OtherLooks[] = {0, 3, 6};
	const int32 SmallLooks[] = {8, 9, 10, 11, 9, 10}; // of FWalkingBody; 9 and 10 wear no smock: the ones for the middle school
	int32 ClothesOf(int32 Who) { return Who / 5 * 5 + Who % 5 * 2 + 1; } // of the grown bodies; City/PersonMesh gives the beard to every fourth of them
	constexpr int32 Bearded = 0;				// of FWalkingBody's looks
	constexpr int32 JokeRoom = 3021;				// building 3, Casalegno: a class on the first floor
	constexpr float Awake = 1300.f;					// cm: nearer than this they move
	const float Sizes[] = {0.8f, 1.f, 1.17f, 1.f, 1.f}; // by stage; up to the middle school of the child models, 1.28 m tall

	FIntPoint CellOf(const FVector& P) { return FIntPoint(FMath::FloorToInt(P.X / Cell), FMath::FloorToInt(P.Y / Cell)); }
	bool IsGrown(int32 Kind) { return Kind == Teacher || Kind == Stands || Kind == Clerk || Kind == Visitor; }
	bool Between(float Hour, float From, float To) { return Hour >= From && Hour < To; }

	struct FLine
	{
		const TCHAR *Italian, *English;
	};
	const FLine TeacherSays[] = {
		{TEXT("Buongiorno. Siamo in mezzo a una lezione, mi dica in fretta."), TEXT("Good morning. We are in the middle of a lesson, be quick.")},
		{TEXT("Se cerca la segreteria, scenda al piano terra."), TEXT("If you are looking for the office, go down to the ground floor.")},
		{TEXT("Ragazzi, silenzio! Scusi, diceva?"), TEXT("Quiet, everyone! Sorry, you were saying?")},
		{TEXT("Domani c'\u00E8 la verifica, e oggi nessuno ha domande. Strano, vero?"), TEXT("There is a test tomorrow, and nobody has questions today. Odd, isn't it?")},
		{TEXT("Adesso devo proprio riprendere. Buona giornata."), TEXT("I really must go on now. Have a good day.")}};
	const FLine ClerkSays[] = {
		{TEXT("Buongiorno. Ha preso il numero?"), TEXT("Good morning. Did you take a number?")},
		{TEXT("Per quel modulo serve la fotocopia. E la fotocopiatrice \u00E8 rotta."), TEXT("That form needs a photocopy. And the copier is broken.")},
		{TEXT("Il sistema oggi \u00E8 lento. Anche ieri, a dire il vero."), TEXT("The system is slow today. Yesterday too, to be honest.")},
		{TEXT("Torni domani mattina, che c'\u00E8 meno gente."), TEXT("Come back tomorrow morning, there are fewer people.")}};
	const FLine VisitorSays[] = {
		{TEXT("Aspetto da mezz'ora. Non passi davanti, eh."), TEXT("I have been waiting for half an hour. No jumping the queue.")},
		{TEXT("Sono qui solo per una firma."), TEXT("I am only here for a signature.")}};
}

ARoomPeople::ARoomPeople()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	for (int32 i = 0; i < NumPeople; ++i)
	{
		USceneComponent* C = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("Place%d"), i));
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		Places.Add(C);
	}
}

void ARoomPeople::BeginPlay()
{
	Super::BeginPlay();
	FSantaRitaData Gameplay, Data;
	if (!Gameplay.Load(GetWorld()) || !Data.Load(GetWorld(), TEXT("../import/santa_rita_scatter.json"), Gameplay.AxisMode))
	{
		return;
	}
	auto Read = [this, &Data](const TArray<TSharedPtr<FJsonValue>>& Rows)
	{
		for (const TSharedPtr<FJsonValue>& RowValue : Rows)
		{
			// east, south, heading, scale, height from the sidewalk, stage x 10 + role, room
			const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
			if (!RowValue.IsValid() || !RowValue->TryGetArray(Row) || Row->Num() < 7)
			{
				continue;
			}
			const double East = (*Row)[0]->AsNumber(), South = (*Row)[1]->AsNumber(), Angle = FMath::DegreesToRadians((*Row)[2]->AsNumber());
			const int32 Code = int32((*Row)[5]->AsNumber());
			FSeat Seat;
			Seat.At = Data.ToWorld(East, South);
			Seat.Yaw = (Data.ToWorld(East + FMath::Cos(Angle), South + FMath::Sin(Angle)) - Seat.At).Rotation().Yaw;
			Seat.At.Z = (*Row)[4]->AsNumber() * 100.0 + 5.0;
			Seat.Seat = 44.f * float((*Row)[3]->AsNumber());
			Seat.Role = Code % 10;
			Seat.Stage = FMath::Clamp(Code / 10, 0, int32(Adults));
			Seat.Room = int32((*Row)[6]->AsNumber());
			if (Seat.Role == Eater)
			{
				Canteens.Add(Seat.Room / 1000);
			}
			if (Joke == INDEX_NONE && Seat.Room == JokeRoom && Seat.Role == Pupil)
			{
				Joke = Seats.Num();
			}
			Cells.FindOrAdd(CellOf(Seat.At)).Add(Seats.Add(Seat));
		}
	};
	const TSharedPtr<FJsonObject>* Models = nullptr;
	if (Data.Root->TryGetObjectField(TEXT("instances"), Models))
	{
		for (const auto& Entry : (*Models)->Values) // auto: the type of the key is not the same in every Unreal version
		{
			const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
			if (FString(*Entry.Key).StartsWith(TEXT("SM_Room_Chair")) && Entry.Value.IsValid() && Entry.Value->TryGetArray(Rows))
			{
				Read(*Rows);
			}
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* StandRows = nullptr;
	if (Data.Root->TryGetArrayField(TEXT("stands"), StandRows))
	{
		Read(*StandRows);
	}
	if (Seats.IsEmpty())
	{
		return;
	}
	for (int32 i = 0; i < NumPeople; ++i)
	{
		const int32 Small = i - NumShown;
		const int32 Face = Small >= 0 ? SmallLooks[Small % 6] : i < NumYoung ? YoungLooks[i % 5] : OtherLooks[(i - NumYoung) % 3];
		People.AddDefaulted_GetRef().Build(this, Places[i], Face, 0.f, Small >= 0 ? Small / 6 + Small % 6 * 2 + 1 : ClothesOf(i), EWearer::Indoors); // each face in other clothes
		Places[i]->SetVisibility(false, true);
	}
	TArray<UStaticMeshComponent*> Parts;
	GetComponents(Parts);
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->SetCastShadow(false); // lamps of rooms cast none either
	}
	Sitting.Init(INDEX_NONE, NumPeople);
	Turned.SetNumZeroed(NumPeople);
	UE_LOG(LogRoomPeople, Log, TEXT("Rooms: %d chairs with an owner"), Seats.Num());
}

bool ARoomPeople::IsYoung(const FSeat& Seat)
{
	return !IsGrown(Seat.Role) && Seat.Stage != Adults;
}

bool ARoomPeople::IsSmall(int32 Index) const
{
	return Index != Joke && IsYoung(Seats[Index]) && Seats[Index].Stage <= Middle;
}

bool ARoomPeople::IsTaken(int32 Index) const
{
	const FSeat& Seat = Seats[Index];
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	const int32 Slot = FMath::FloorToInt(Hour); // rooms change use on the hour
	const float Mine = CityCalendar::Chance(Day.Index, Index, 501), Whole = CityCalendar::Chance(Day.Index, Seat.Room, 510 + Slot);
	if (Seat.Stage == Adults)
	{
		const bool bAugust = Day.Month == 8 && Day.Date > 7 && Day.Date < 24;
		switch (Seat.Role)
		{
		case Clerk:
		case Visitor:
			return !CityCalendar::IsFeast(Day) && Day.Weekday < 5 && (Between(Hour, 8.5f, 12.6f) || Between(Hour, 13.6f, 17.2f)) &&
				Mine < (Seat.Role == Visitor ? 0.35f : 0.85f) * (bAugust ? 0.3f : 1.f);
		case Eater: // the canteen of the CRAL: lunch, and dinner after sport
			return !bAugust && ((Between(Hour, 12.4f, 14.2f) && Mine < 0.45f) || (Between(Hour, 19.5f, 22.3f) && Mine < 0.55f));
		case Pupil:
		case Laboratory:
		case Teacher: // the workshops of the theatre, after school
			return CityCalendar::IsSchool(Day) && Between(Hour, 16.8f, 18.6f) && Mine < 0.8f;
		default:
			return false;
		}
	}
	if (!CityCalendar::IsSchool(Day))
	{
		return false;
	}
	if (Seat.Role == Clerk || Seat.Role == Visitor)
	{
		return Seat.Role == Clerk ? Between(Hour, 7.8f, 15.6f) && Mine < 0.85f : Between(Hour, 8.6f, 12.f) && CityCalendar::Chance(Day.Index, Index, 540 + Slot) < 0.3f;
	}
	// each class comes in and goes out within a few minutes
	const bool bLong = Seat.Stage <= Primary;
	const float Late = 0.12f * CityCalendar::Chance(Day.Index, Seat.Room, 502);
	if (!Between(Hour, (bLong ? 8.45f : 7.95f) + Late, (bLong ? 16.3f : 13.9f) + Late))
	{
		return false;
	}
	const bool bLunch = bLong && Between(Hour, 12.4f + Late, 13.5f + Late) && Canteens.Contains(Seat.Room / 1000);
	if (Seat.Role == Eater)
	{
		return bLunch && Mine < 0.9f;
	}
	if (bLunch || Whole > (Seat.Role == Laboratory ? 0.4f : Seat.Role == Reader ? 0.5f : 0.88f))
	{
		return false; // at lunch, in the gym, in another room
	}
	const bool bBreak = Between(Hour, 10.45f, 10.7f);
	switch (Seat.Role)
	{
	case Teacher:
	case Stands: // one teacher: at the desk or by the board
		return (CityCalendar::Chance(Day.Index, Seat.Room, 570 + Slot) < 0.45f) == (Seat.Role == Teacher);
	case Reader:
		return Mine < 0.35f;
	case Child:
		return Mine < 0.75f;
	default:
		return Index == Joke || Mine < (bBreak ? 0.35f : 0.9f);
	}
}

int32 ARoomPeople::GetShown() const
{
	int32 N = 0;
	for (int32 Index : Sitting)
	{
		N += Index != INDEX_NONE;
	}
	return N;
}

int32 ARoomPeople::CountTaken(int32 Kind) const
{
	int32 N = 0;
	for (int32 i = 0; Weather && i < Seats.Num(); ++i)
	{
		N += (Kind == 0 || Seats[i].Role == Kind) && IsTaken(i);
	}
	return N;
}

bool ARoomPeople::CanSee(const FVector& Eye, const FVector& Ahead, int32 Index) const
{
	const FVector Head = Seats[Index].At + FVector(0.0, 0.0, 100.0), Way = Head - Eye;
	const double Far = Way.Size();
	if (Far > 1800.0 || (Far > 150.0 && FVector::DotProduct(Way / Far, Ahead) < 0.5))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(RoomPeople), false, this);
	if (const APlayerController* Controller = GetWorld()->GetFirstPlayerController())
	{
		Params.AddIgnoredActor(Controller->GetPawn());
	}
	FHitResult Hit;
	// an eye that is inside a cupboard hides nobody
	return !GetWorld()->LineTraceSingleByObjectType(Hit, Eye, Head, FCollisionObjectQueryParams(ECC_WorldStatic), Params) || Hit.bStartPenetrating;
}

void ARoomPeople::Place(int32 Who, int32 Index)
{
	Sitting[Who] = Index;
	Turned[Who] = 0.f;
	Places[Who]->SetVisibility(Index != INDEX_NONE, true);
	if (Index == INDEX_NONE)
	{
		return;
	}
	const FSeat& Seat = Seats[Index];
	const float Size = IsGrown(Seat.Role) || Seat.Stage == Adults ? 1.f : Index == Joke ? 0.76f : Sizes[Seat.Stage] * (0.95f + 0.1f * CityCalendar::Chance(0, Index, 503));
	const FRotator Turn(0.f, Seat.Yaw, 0.f);
	Places[Who]->SetWorldLocationAndRotation(Seat.At + Turn.Vector() * (Seat.Role == Stands ? 0.0 : 3.0), Turn);
	Places[Who]->SetWorldScale3D(FVector(Size));
	Pose(Who, FVector::ZeroVector, 0.f);
}

void ARoomPeople::Pose(int32 Who, const FVector& Me, float DeltaSeconds)
{
	const int32 Index = Sitting[Who];
	const FSeat& Seat = Seats[Index];
	FWalkingBody& Body = People[Who];
	if (!Body.Trunk)
	{
		return;
	}
	const float Size = Places[Who]->GetRelativeScale3D().X, Own = Clock * (0.8f + 0.05f * (Index % 9)) + Index * 1.7f;
	// some of them follow the player with their eyes
	const FVector To = Me - Seat.At;
	const float Aside = FMath::FindDeltaAngleDegrees(Seat.Yaw, float(To.Rotation().Yaw));
	const bool bWatches = To.Size2D() < 700.0 && FMath::Abs(To.Z) < 250.0 && (IsGrown(Seat.Role) || Index % 5 < 2) && FMath::Abs(Aside) < 110.f;
	Turned[Who] = FMath::FInterpTo(Turned[Who], bWatches ? FMath::Clamp(Aside, -38.f, 38.f) : 4.f * FMath::Sin(Own * 0.4f), DeltaSeconds, 2.5f);
	if (Seat.Role == Stands)
	{
		Body.Swing(0.f, 0.f);
		// explaining, a hand now and then towards the board
		const float Point = FMath::SmoothStep(0.5f, 0.9f, FMath::Sin(Own * 0.35f));
		Body.Hold(FWalkingBody::RightArm, FRotator(FMath::Lerp(24.f + 8.f * FMath::Sin(Own), 70.f, Point), 0.f, 0.f), FMath::Lerp(64.f, 15.f, Point));
		Body.Hold(FWalkingBody::LeftArm, FRotator(14.f + 5.f * FMath::Cos(Own * 0.8f), 0.f, 0.f), 60.f);
	}
	else
	{
		const float Up = Seat.Seat / Size;
		Body.Sit(Up, Seat.Role == Visitor ? 0.f : 7.f);
		// the top of the table, 30 cm above the seat, from the shoulders
		const float Below = Body.ShoulderOverSeat() - (Seat.Stage == Nursery ? 27.f : Seat.Stage == Middle ? 35.f : 31.f) / Size, Arm = IsSmall(Index) ? 0.8f : 1.f;
		if (Seat.Role == Visitor)
		{
			Body.Reach(FWalkingBody::RightArm, 34.f, 40.f);
			Body.Reach(FWalkingBody::LeftArm, 34.f, 40.f);
		}
		else if (Seat.Role == Eater)
		{
			const float Bite = FMath::SmoothStep(0.55f, 0.85f, FMath::Sin(Own));
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(38.f, 22.f, Bite) * Arm, FMath::Lerp(Below, -8.f, Bite));
			Body.Reach(FWalkingBody::LeftArm, 38.f * Arm, Below);
		}
		else
		{
			Body.Reach(FWalkingBody::RightArm, 37.f * Arm + 1.5f * FMath::Sin(Own * 5.f), Below);
			Body.Reach(FWalkingBody::LeftArm, 34.f * Arm, Below);
			// a hand goes up for some seconds
			if ((Seat.Role == Pupil || Seat.Role == Child) && CityCalendar::Chance(int32(Clock / 7.f), Index, 504) < 0.05f)
			{
				Body.Hold(FWalkingBody::RightArm, FRotator(168.f, 0.f, 0.f), 12.f);
			}
		}
	}
	Body.Trunk->AddLocalRotation(FRotator(0.f, Turned[Who], 0.f));
}

void ARoomPeople::Look(const FVector& Me, const FVector& Eye, const FVector& Ahead)
{
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	// after a jump in time or place everything may change at once
	const bool bAll = Day.Index != SeenDay || FMath::Abs(Hour - SeenHour) > 0.2f || FVector::Dist(Eye, SeenEye) > 800.0;
	SeenDay = Day.Index;
	SeenHour = Hour;
	SeenEye = Eye;

	TArray<TPair<double, int32>> Near;
	TMap<int32, double> Rooms; // how far the nearest taken chair of each is
	bInside = false;
	const FIntPoint Mid = CellOf(Me);
	for (int32 dx = -3; dx <= 3; ++dx)
	{
		for (int32 dy = -3; dy <= 3; ++dy)
		{
			const TArray<int32>* Here = Cells.Find(Mid + FIntPoint(dx, dy));
			for (int32 k = 0; Here && k < Here->Num(); ++k)
			{
				const FSeat& Seat = Seats[(*Here)[k]];
				const double Flat = FVector::Dist2D(Seat.At, Me), Up = FMath::Abs(Seat.At.Z + 90.0 - Me.Z);
				bInside |= Flat < 900.0 && Up < 150.0;
				const double Far = Flat + FMath::Max(0.0, Up - 150.0) * 5.0; // the player's own floor first
				if (Far < Reach && IsTaken((*Here)[k]))
				{
					Near.Emplace(Far, (*Here)[k]);
					double& Room = Rooms.FindOrAdd(Seat.Room, Far);
					Room = FMath::Min(Room, Far);
				}
			}
		}
	}
	// whole rooms, the nearest first: who walks into a class must not find half of it
	Near.Sort(
		[this, &Rooms](const TPair<double, int32>& A, const TPair<double, int32>& B)
		{
			const int32 RoomA = Seats[A.Value].Room, RoomB = Seats[B.Value].Room;
			const double FarA = Rooms[RoomA], FarB = Rooms[RoomB];
			return RoomA == RoomB ? A.Key < B.Key : FarA != FarB ? FarA < FarB : RoomA < RoomB;
		});
	int32 Young = 0;
	Near.RemoveAll([this, &Young](const TPair<double, int32>& One) { return IsYoung(Seats[One.Value]) && ++Young > MostYoung; });
	Near.SetNum(FMath::Min(Near.Num(), NumShown));
	TSet<int32> Wanted;
	for (const TPair<double, int32>& One : Near)
	{
		Wanted.Add(One.Value);
	}
	for (int32 i = 0; i < NumPeople; ++i)
	{
		if (Sitting[i] != INDEX_NONE && Wanted.Remove(Sitting[i]) == 0 && (bAll || !CanSee(Eye, Ahead, Sitting[i])))
		{
			Place(i, INDEX_NONE);
		}
	}
	for (const TPair<double, int32>& One : Near)
	{
		if (!Wanted.Contains(One.Value) || (!bAll && CanSee(Eye, Ahead, One.Value)))
		{
			continue;
		}
		// always the same face when it is free; no grey hair or beard among the pupils
		const FSeat& Seat = Seats[One.Value];
		const int32 From = IsSmall(One.Value) ? NumShown : 0, Num = From > 0 ? NumPupils : NumShown;
		const int32 First = int32(CityCalendar::Chance(0, Seat.Role == Teacher || Seat.Role == Stands ? -Seat.Room : One.Value, 505) * Num);
		for (int32 k = 0; k < Num; ++k)
		{
			const int32 Who = From + (First + k) % Num;
			if (Sitting[Who] == INDEX_NONE && (From == 0 || Seat.Stage != Middle || SmallLooks[(Who - From) % 6] == 9 || SmallLooks[(Who - From) % 6] == 10) &&
				(One.Value != Joke || (Who >= NumYoung && OtherLooks[(Who - NumYoung) % 3] == Bearded && ClothesOf(Who) % 4 == 0)) && (From > 0 || Who < NumYoung || One.Value == Joke || !IsYoung(Seat)))
			{
				Place(Who, One.Value);
				break;
			}
		}
	}
}

void ARoomPeople::Tick(float DeltaSeconds)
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
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Weather || !Pawn)
	{
		return;
	}
	const FVector Me = Pawn->GetActorLocation();
	Clock += DeltaSeconds;
	if (Clock >= NextLook)
	{
		NextLook = Clock + 0.25f;
		FVector Eye;
		FRotator Turn;
		Controller->GetPlayerViewPoint(Eye, Turn);
		Look(Me, Eye, Turn.Vector());
	}
	Facing = INDEX_NONE;
	double Best = 260.0;
	int32 Class = 0, Room = INDEX_NONE;
	for (int32 i = 0; i < NumPeople; ++i)
	{
		if (Sitting[i] == INDEX_NONE)
		{
			continue;
		}
		const FSeat& Seat = Seats[Sitting[i]];
		const FVector To = Seat.At - Me;
		if (FMath::Abs(To.Z + 90.0) > 160.0 || To.Size2D() > Awake)
		{
			continue;
		}
		Pose(i, Me, DeltaSeconds);
		if (IsGrown(Seat.Role) && To.Size2D() < Best && FVector::DotProduct(To.GetSafeNormal2D(), Pawn->GetActorForwardVector()) > 0.4)
		{
			Best = To.Size2D();
			Facing = Sitting[i];
		}
		if (Seat.Role == Pupil && To.Size2D() < 330.0 && Seat.Stage <= Middle)
		{
			Room = Class++ == 0 || Room == Seat.Room ? Seat.Room : Room;
		}
	}
	// a class greets who comes in, once
	const float Now = float(GetWorld()->GetTimeSeconds());
	if (Class >= 3 && Room != Greeted && Now > GreetedAt + 20.f)
	{
		Greeted = Room;
		GreetedAt = Now;
		SaidItalian = TEXT("Buon-gior-no!");
		SaidEnglish = TEXT("Good mor-ning!");
		SaidUntil = Now + 3.f;
	}
}

bool ARoomPeople::Talk()
{
	if (Facing == INDEX_NONE)
	{
		return false;
	}
	const int32 Kind = Seats[Facing].Role, Turn = Facing + Spoken++;
	const FLine& Line = Kind == Clerk ? ClerkSays[Turn % UE_ARRAY_COUNT(ClerkSays)]
		: Kind == Visitor			  ? VisitorSays[Turn % UE_ARRAY_COUNT(VisitorSays)]
									  : TeacherSays[Turn % UE_ARRAY_COUNT(TeacherSays)];
	SaidItalian = Line.Italian;
	SaidEnglish = Line.English;
	SaidUntil = float(GetWorld()->GetTimeSeconds()) + 5.f;
	return true;
}

FString ARoomPeople::GetWords(bool bItalian) const
{
	if (GetWorld()->GetTimeSeconds() < SaidUntil)
	{
		return FString::Printf(TEXT("\u00AB%s\u00BB"), bItalian ? *SaidItalian : *SaidEnglish);
	}
	return Facing != INDEX_NONE ? FString(bItalian ? TEXT("G: parla") : TEXT("G: talk")) : FString();
}
