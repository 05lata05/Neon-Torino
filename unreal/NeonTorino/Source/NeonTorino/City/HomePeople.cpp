#include "HomePeople.h"

#include "CityCalendar.h"
#include "CityWeather.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "SantaRitaData.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHomePeople, Log, All);

namespace HomeLife
{
	constexpr double CellSize = 2000.0, Nearby = 7500.0, Watched = 4500.0; // cm: lent within Nearby; nobody appears or vanishes in view within Watched
	constexpr double DoorWatched = 700.0;								   // cm: nearer than this nobody walks through a closed door
	constexpr double Animated = 6000.0;

	// art/tools/build_facades.py, cm: top of the slab over the floor, middle of the railing from the wall, its top over the floor by model
	constexpr float Slab = 5.f, RailOut = 105.f, RailTops[3] = {106.5f, 106.5f, 102.f};
	constexpr float Sidewalk = 5.f, Doorstep = 14.f, StepEnd = 165.f; // cm: heights; where the step ends, along the way out
	constexpr float Behind = 120.f, Before = 100.f, Leaf = 42.f;	  // cm: start of the way behind the wall, in front of it, middle of a leaf of the door
	constexpr float Along = 4500.f;									  // cm walked on the sidewalk, at most
	constexpr float StandHip = 90.f, StandShoulder = 140.f;			  // joints of City/WalkingBody, for its size 1
	constexpr int32 NumFaces = 8;									  // the grown-ups of City/WalkingBody
	constexpr float Stay = 3.f;										  // visits to the balcony in an hour of the game: 40 seconds each

	FIntPoint CellAt(const FVector& P) { return FIntPoint(FMath::FloorToInt(P.X / CellSize), FMath::FloorToInt(P.Y / CellSize)); }
	float Bell(float Hour, float At, float Wide) { return FMath::Exp(-FMath::Square((Hour - At) / Wide)); }

	enum class EHousehold : uint8
	{
		Old,
		Worker,
		Student,
		Family // one goes to work, somebody stays
	};
	EHousehold KindOf(int32 Home)
	{
		const float Dice = CityCalendar::Chance(0, Home, 901);
		return Dice < 0.3f ? EHousehold::Old : Dice < 0.65f ? EHousehold::Worker : Dice < 0.78f ? EHousehold::Student : EHousehold::Family;
	}
	int32 LookFor(int32 Home)
	{
		static const int32 Old[] = {3, 6}, Others[] = {0, 1, 2, 4, 5, 7};
		const float Dice = CityCalendar::Chance(0, Home, 902);
		return KindOf(Home) == EHousehold::Old ? Old[FMath::Min(1, int32(Dice * 2.f))] : Others[FMath::Min(5, int32(Dice * 6.f))];
	}
	bool IsAway(int32 Home, const FCityDay& Day)
	{
		const int32 First = 212 + int32(CityCalendar::Chance(0, Home, 903) * 12.f); // 212: the first of August
		return CityCalendar::Chance(0, Home, 904) < 0.55f && Day.Index >= First && Day.Index < First + 10 + int32(CityCalendar::Chance(0, Home, 905) * 11.f);
	}

	// the point S cm along the way, and its direction
	FVector PointAt(const FVector (&Points)[4], float S, FVector& Dir)
	{
		double Left = S;
		FVector At = Points[0];
		for (int32 i = 1; i < 4; ++i)
		{
			const double Long = FVector::Dist2D(Points[i - 1], Points[i]);
			if (Long < 1.0)
			{
				continue;
			}
			Dir = (Points[i] - Points[i - 1]).GetSafeNormal2D();
			At = Points[i - 1] + Dir * FMath::Clamp(Left, 0.0, Long);
			if (Left <= Long)
			{
				break;
			}
			Left -= Long;
		}
		return At;
	}
	float LengthOf(const FVector (&Points)[4])
	{
		return float(FVector::Dist2D(Points[0], Points[1]) + FVector::Dist2D(Points[1], Points[2]) + FVector::Dist2D(Points[2], Points[3]));
	}

	// on their feet, leaning forwards and turned at the hips (degrees)
	void Stand(FWalkingBody& Body, float Lean, float Turn)
	{
		Body.Swing(0.f, 0.f);
		const FVector Hip(0.f, 0.f, StandHip * Body.GetSize());
		const FRotator Bent(-Lean, Turn, 0.f);
		Body.Trunk->SetRelativeLocationAndRotation(Hip - Bent.RotateVector(Hip), Bent);
	}
	// a hand to a point in front of the feet and above them (cm), wherever the trunk leans; after Stand
	void Touch(FWalkingBody& Body, int32 Arm, float Front, float Up)
	{
		const FVector Joint(0.f, Body.Shoulder(Arm == FWalkingBody::LeftArm).Y, StandShoulder * Body.GetSize());
		const FVector Local = Body.Trunk->GetRelativeTransform().InverseTransformPosition(FVector(Front, Joint.Y, Up));
		Body.Reach(Arm, float(Local.X), float(Joint.Z - Local.Z));
	}

	double Cross(const FVector2D& A, const FVector2D& B, const FVector2D& C) { return (B.X - A.X) * (C.Y - A.Y) - (B.Y - A.Y) * (C.X - A.X); }
	bool Crosses(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FVector2D& D)
	{
		return Cross(A, B, C) * Cross(A, B, D) < 0.0 && Cross(C, D, A) * Cross(C, D, B) < 0.0;
	}
	UStaticMesh* Model(const TCHAR* Path) { return LoadObject<UStaticMesh>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet); }
}

AHomePeople::AHomePeople()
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
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Cube = CubeFinder.Object;
	Cylinder = CylinderFinder.Object;
}

void AHomePeople::BeginPlay()
{
	Super::BeginPlay();
	ReadHomes();
	if (Columns.IsEmpty() && Doors.IsEmpty())
	{
		SetActorTickEnabled(false);
		return;
	}
	for (int32 i = 0; i < NumPeople; ++i)
	{
		const int32 Face = i % HomeLife::NumFaces, Again = i / HomeLife::NumFaces;
		if (!People.AddDefaulted_GetRef().Build(this, Places[i], Face, 0.f, (Face * 2 + Again * 3 + 1) % 8, EWearer::Indoors))
		{
			UE_LOG(LogHomePeople, Log, TEXT("Homes: the models are not imported yet, nobody at home"));
			People.Reset();
			SetActorTickEnabled(false);
			return;
		}
		for (int32 k = 0; k < NumThings; ++k)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetupAttachment(Root);
			C->SetMobility(EComponentMobility::Movable);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->RegisterComponent();
			Things.Add(C);
		}
		Places[i]->SetVisibility(false, true);
	}
	TArray<UStaticMeshComponent*> Parts;
	GetComponents(Parts);
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->SetCastShadow(false); // who walks in the street gets one in Place
	}
	Guests.SetNum(NumPeople);
}

void AHomePeople::ReadHomes()
{
	FSantaRitaData Gameplay, Layout, Scatter;
	if (!Gameplay.Load(GetWorld()) || !Layout.Load(GetWorld(), TEXT("../import/santa_rita_facades.json"), Gameplay.AxisMode) ||
		!Scatter.Load(GetWorld(), TEXT("../import/santa_rita_scatter.json"), Gameplay.AxisMode))
	{
		return;
	}
	double Unit = 1.5;
	Layout.Root->TryGetNumberField(TEXT("unit"), Unit);
	TArray<FVector2D> DoorAt, DoorOut; // metres
	int32 Total = 0;
	for (const TSharedPtr<FJsonValue>& V : Layout.Array(TEXT("buildings")))
	{
		const TSharedPtr<FJsonObject> Building = V->AsObject();
		const TArray<TSharedPtr<FJsonValue>>* Walls = nullptr;
		double Levels = 0, Ground = 4, Floor = 3, Index = 0;
		if (!Building.IsValid() || !Building->TryGetArrayField(TEXT("walls"), Walls) || !Building->TryGetNumberField(TEXT("levels"), Levels))
		{
			continue;
		}
		Building->TryGetNumberField(TEXT("groundFloorHeight"), Ground);
		Building->TryGetNumberField(TEXT("floorHeight"), Floor);
		Building->TryGetNumberField(TEXT("building"), Index);
		const int32 Floors = FMath::Max(0, int32(Levels) - 1), FirstHome = Total, FirstDoor = Doors.Num();
		const float Rail = HomeLife::RailTops[uint32(int32(Index) * 7919 + 13) % 3u]; // the railing AFacadeKit picks for this building
		for (const TSharedPtr<FJsonValue>& WallValue : *Walls)
		{
			const TSharedPtr<FJsonObject> Wall = WallValue->AsObject();
			double FE, FS, TE, TS, NE, NS, Scale = 1;
			FString GroundRow, UpperRow;
			if (!Wall.IsValid() || !FSantaRitaData::ReadPoint(Wall->TryGetField(TEXT("from")), FE, FS) ||
				!FSantaRitaData::ReadPoint(Wall->TryGetField(TEXT("to")), TE, TS) || !FSantaRitaData::ReadPoint(Wall->TryGetField(TEXT("normal")), NE, NS) ||
				!Wall->TryGetStringField(TEXT("ground"), GroundRow) || !Wall->TryGetStringField(TEXT("upper"), UpperRow))
			{
				continue;
			}
			Wall->TryGetNumberField(TEXT("scale"), Scale);
			const FVector2D From(FE, FS), Dir = (FVector2D(TE, TS) - From).GetSafeNormal(), Out(NE, NS);
			const double Step = Unit * Scale;
			int32 At = 0;
			for (const TCHAR Letter : UpperRow) // the widths of the pieces, in units, as in tools/facade_kit.mjs
			{
				if (Letter == TEXT('B') && Floors > 0)
				{
					const FVector2D P = From + Dir * ((At + 1) * Step);
					FColumn Column;
					Column.Foot = Layout.ToWorld(P.X, P.Y, Ground);
					Column.Out = (Layout.ToWorld(P.X + Out.X, P.Y + Out.Y, Ground) - Column.Foot).GetSafeNormal2D();
					Column.Rail = Rail;
					Column.Rise = float(Floor) * 100.f;
					Column.Floors = Floors;
					Column.First = Total;
					Total += Floors;
					ColumnCells.FindOrAdd(HomeLife::CellAt(Column.Foot)).Add(Columns.Add(Column));
				}
				At += Letter == TEXT('B') ? 2 : 1;
			}
			At = 0;
			for (const TCHAR Letter : GroundRow)
			{
				if (Letter == TEXT('E'))
				{
					DoorAt.Add(From + Dir * ((At + 1) * Step + HomeLife::Leaf * 0.01));
					DoorOut.Add(Out);
					Doors.AddDefaulted();
				}
				At += Letter == TEXT('E') ? 2 : Letter == TEXT('S') || Letter == TEXT('D') ? 3 : 1;
			}
		}
		Total = FMath::Max(Total, FirstHome + Floors * 2); // blocks without balconies have their households too
		for (int32 i = FirstDoor; i < Doors.Num(); ++i)
		{
			Doors[i].First = FirstHome;
			Doors[i].Num = Total - FirstHome;
		}
	}
	const int32 AllDoors = Doors.Num();
	FindWays(Gameplay, Scatter, DoorAt, DoorOut);
	UE_LOG(LogHomePeople, Log, TEXT("Homes: %d households, %d columns of balconies, %d of %d entrances with a way to the sidewalk"), Total, Columns.Num(), Doors.Num(), AllDoors);
}

void AHomePeople::FindWays(const FSantaRitaData& Data, const FSantaRitaData& Scatter, const TArray<FVector2D>& At, const TArray<FVector2D>& Out)
{
	// all in metres, [east, south]
	struct FStrip
	{
		FVector2D A, Dir;
		double Length;
	};
	TArray<FVector2D> Nodes;
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FSantaRitaData::ReadPoint(N, E, S);
		Nodes.Emplace(E, S);
	}
	TArray<FStrip> Strips;
	for (const TSharedPtr<FJsonValue>& V : Scatter.Array(TEXT("walks")))
	{
		const TArray<TSharedPtr<FJsonValue>>& W = V->AsArray();
		if (W.Num() < 4 || !Nodes.IsValidIndex(int32(W[0]->AsNumber())) || !Nodes.IsValidIndex(int32(W[1]->AsNumber())))
		{
			continue;
		}
		const FVector2D A = Nodes[int32(W[0]->AsNumber())], B = Nodes[int32(W[1]->AsNumber())], Dir = (B - A).GetSafeNormal();
		for (const int32 Side : {1, -1})
		{
			const double Offset = W[Side > 0 ? 2 : 3]->AsNumber();
			if (Offset > 0.0)
			{
				Strips.Add({A + FVector2D(-Dir.Y, Dir.X) * (Offset * Side), Dir, FVector2D::Distance(A, B)});
			}
		}
	}
	TArray<TPair<FVector2D, FVector2D>> Axes; // of the streets: nobody crosses them
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		if (E.Num() >= 2 && Nodes.IsValidIndex(int32(E[0]->AsNumber())) && Nodes.IsValidIndex(int32(E[1]->AsNumber())))
		{
			Axes.Emplace(Nodes[int32(E[0]->AsNumber())], Nodes[int32(E[1]->AsNumber())]);
		}
	}
	// what stands in the way: X, Y and radius; a car is three circles
	constexpr double Square = 30.0;
	auto SquareOf = [](const FVector2D& P) { return FIntPoint(FMath::FloorToInt(P.X / Square), FMath::FloorToInt(P.Y / Square)); };
	TMap<FIntPoint, TArray<FVector>> Obstacles;
	const TSharedPtr<FJsonObject>* Models = nullptr;
	if (Scatter.Root->TryGetObjectField(TEXT("instances"), Models))
	{
		for (const auto& Entry : (*Models)->Values) // auto: the type of the key is not the same in every Unreal version
		{
			const FString Name(*Entry.Key);
			const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
			if (Name.StartsWith(TEXT("SM_Room")) || Name.StartsWith(TEXT("SM_Road")) || !Entry.Value.IsValid() || !Entry.Value->TryGetArray(Rows))
			{
				continue;
			}
			const bool bCar = Name.StartsWith(TEXT("SM_Car"));
			const bool bWide = bCar || Name.Contains(TEXT("Hedge")) || Name.Contains(TEXT("Dumpster")) || Name.Contains(TEXT("Barrier"));
			const double Radius = bWide ? 1.0 : Name.StartsWith(TEXT("SM_Tree")) ? 0.35 : 0.25;
			for (const TSharedPtr<FJsonValue>& RowValue : *Rows)
			{
				const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
				if (!RowValue.IsValid() || !RowValue->TryGetArray(Row) || Row->Num() < 3)
				{
					continue;
				}
				const FVector2D P((*Row)[0]->AsNumber(), (*Row)[1]->AsNumber());
				const double Angle = FMath::DegreesToRadians((*Row)[2]->AsNumber());
				for (int32 k = bCar ? -1 : 0; k <= (bCar ? 1 : 0); ++k)
				{
					const FVector2D C = P + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * (1.3 * k);
					Obstacles.FindOrAdd(SquareOf(C)).Emplace(C.X, C.Y, Radius);
				}
			}
		}
	}

	TArray<FDoor> Good;
	for (int32 i = 0; i < Doors.Num(); ++i)
	{
		const FVector2D Front = At[i] + Out[i] * (HomeLife::Before * 0.01);
		TArray<FVector> Around;
		const FIntPoint Mid = SquareOf(At[i]);
		for (int32 dx = -1; dx <= 1; ++dx)
		{
			for (int32 dy = -1; dy <= 1; ++dy)
			{
				if (const TArray<FVector>* Some = Obstacles.Find(Mid + FIntPoint(dx, dy)))
				{
					Around.Append(*Some);
				}
			}
		}
		double Best = 1e9;
		FVector2D Goal = FVector2D::ZeroVector, Ends[2] = {FVector2D::ZeroVector, FVector2D::ZeroVector};
		for (const FStrip& Strip : Strips)
		{
			const double T0 = FVector2D::DotProduct(Front - Strip.A, Strip.Dir);
			if (T0 < -3.0 || T0 > Strip.Length + 3.0 || FVector2D::Distance(Front, Strip.A + Strip.Dir * T0) > 18.0)
			{
				continue;
			}
			for (const double Shift : {0.0, 2.0, -2.0, 4.0, -4.0, 6.0, -6.0}) // round a parked car or a tree
			{
				const double T = T0 + Shift;
				const FVector2D P = Strip.A + Strip.Dir * T;
				const double Far = FVector2D::Distance(P, Front), Score = Far + FMath::Abs(Shift) * 0.5;
				if (T < 3.0 || T > Strip.Length - 3.0 || Far > 18.0 || Score >= Best || FVector2D::DotProduct(P - At[i], Out[i]) < 0.8)
				{
					continue;
				}
				const bool bBlocked = Around.ContainsByPredicate([&Front, &P](const FVector& O)
					{ return FVector2D::Distance(FMath::ClosestPointOnSegment2D(FVector2D(O), Front, P), FVector2D(O)) < O.Z + 0.3; });
				if (bBlocked || Axes.ContainsByPredicate([&Front, &P](const TPair<FVector2D, FVector2D>& Axis) { return HomeLife::Crosses(Front, P, Axis.Key, Axis.Value); }))
				{
					continue;
				}
				Best = Score;
				Goal = P;
				Ends[0] = P + Strip.Dir * FMath::Min(HomeLife::Along * 0.01, Strip.Length - 3.0 - T);
				Ends[1] = P - Strip.Dir * FMath::Min(HomeLife::Along * 0.01, T - 3.0);
			}
		}
		if (Best > 1e8)
		{
			continue;
		}
		FDoor Door = Doors[i];
		const FVector2D Inside = At[i] - Out[i] * (HomeLife::Behind * 0.01);
		Door.Way[0] = Data.ToWorld(Inside.X, Inside.Y);
		Door.Way[1] = Data.ToWorld(Front.X, Front.Y);
		Door.Way[2] = Data.ToWorld(Goal.X, Goal.Y);
		Door.Ends[0] = Data.ToWorld(Ends[0].X, Ends[0].Y);
		Door.Ends[1] = Data.ToWorld(Ends[1].X, Ends[1].Y);
		DoorCells.FindOrAdd(HomeLife::CellAt(Door.Way[1])).Add(Good.Add(Door));
	}
	Doors = MoveTemp(Good);
}

bool AHomePeople::Plan(int32 Home, const FCityDay& Day, float& Leave, float& Back) const
{
	if (HomeLife::IsAway(Home, Day))
	{
		return false;
	}
	// each has an hour of their own, a few minutes earlier or later every day
	const float Mine = CityCalendar::Chance(0, Home, 910), Evening = CityCalendar::Chance(0, Home, 911);
	const float Late = 0.16f * (CityCalendar::Chance(Day.Index, Home, 912) - 0.5f), Dice = CityCalendar::Chance(Day.Index, Home, 913);
	const HomeLife::EHousehold Sort = HomeLife::KindOf(Home);
	const bool bFeast = CityCalendar::IsFeast(Day);
	if (!bFeast && Day.Weekday < 5)
	{
		switch (Sort)
		{
		case HomeLife::EHousehold::Student:
			Leave = 7.15f + 0.6f * Mine + Late;
			Back = 13.6f + 1.f * Evening + Late;
			return CityCalendar::IsSchool(Day) && Dice < 0.95f;
		case HomeLife::EHousehold::Old: // the shopping
			Leave = 8.8f + 2.f * Mine + Late;
			Back = Leave + 0.8f + 0.7f * Evening;
			return Dice < 0.45f;
		default:
			Leave = 6.9f + 2.f * Mine + Late;
			Back = 17.1f + 2.6f * Evening + Late;
			return Dice < 0.93f;
		}
	}
	if (!bFeast && Sort != HomeLife::EHousehold::Old) // Saturday evening
	{
		Leave = 19.6f + 1.8f * Mine + Late;
		Back = 22.7f + 1.1f * Evening;
		return Dice < 0.4f;
	}
	Leave = 9.5f + 1.8f * Mine + Late; // a walk before lunch
	Back = Leave + 1.f + 1.2f * Evening;
	return Dice < 0.35f;
}

bool AHomePeople::IsHome(int32 Home, const FCityDay& Day, float Hour) const
{
	float Leave = 0.f, Back = 0.f;
	return !HomeLife::IsAway(Home, Day) && (HomeLife::KindOf(Home) == HomeLife::EHousehold::Family || !Plan(Home, Day, Leave, Back) || Hour < Leave || Hour > Back + 0.3f);
}

float AHomePeople::Mood() const
{
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour(), T = Weather->GetTemperature();
	if (Weather->IsRaining() || Weather->GetRainAmount() > 0.05f || Hour < 6.8f || Hour > 23.f)
	{
		return 0.f;
	}
	const float Warm = FMath::SmoothStep(8.f, 21.f, T) * (1.f - 0.7f * FMath::SmoothStep(31.f, 36.f, T));
	const float Light = 1.f - FMath::SmoothStep(0.45f, 0.95f, Weather->GetNight());
	const bool bFree = CityCalendar::IsFeast(Day) || Day.Weekday >= 5;
	return Warm * Light * (bFree ? 1.5f : 1.f) *
		(0.045f * HomeLife::Bell(Hour, 8.3f, 1.f) + 0.055f * HomeLife::Bell(Hour, 11.f, 1.8f) + 0.045f * HomeLife::Bell(Hour, 14.f, 1.3f) + 0.13f * HomeLife::Bell(Hour, 19.3f, 2.3f));
}

bool AHomePeople::IsOnBalcony(int32 Home, float Share) const
{
	if (Share <= 0.f)
	{
		return false;
	}
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	const int32 Visit = FMath::FloorToInt(Hour * HomeLife::Stay + CityCalendar::Chance(0, Home, 920)); // not all at the same minute
	// some live on their balcony, others never go there
	return CityCalendar::Chance(Day.Index, Home, 1000 + Visit) < Share * 2.f * CityCalendar::Chance(0, Home, 921) && IsHome(Home, Day, Hour);
}

float AHomePeople::SpeedOf(int32 Home) const
{
	return (115.f + 35.f * CityCalendar::Chance(0, Home, 930)) * (HomeLife::KindOf(Home) == HomeLife::EHousehold::Old ? 0.7f : 1.f);
}

bool AHomePeople::IsUnderWay(int32 Home, EKind Kind, float& S) const
{
	float Leave = 0.f, Back = 0.f;
	const float Hour = Weather->GetHour();
	// half of them go another way
	if (CityCalendar::Chance(0, Home, 931) < 0.5f || !Plan(Home, Weather->GetDay(), Leave, Back))
	{
		return false;
	}
	S = (Hour - (Kind == Leaves ? Leave : Back)) * Weather->DayMinutes * 2.5f * SpeedOf(Home); // 2.5: seconds of an hour for each minute of the day
	return S > 0.f && S < 9000.f; // the exact length is looked at later
}

void AHomePeople::Route(const FTask& Task, FVector (&Points)[4]) const
{
	if (Task.Kind == Balcony)
	{
		const FColumn& Column = Columns[Task.Site];
		const FVector Floor = Column.Foot + FVector(0.0, 0.0, Task.Floor * Column.Rise + HomeLife::Slab);
		Points[0] = Floor - Column.Out * 60.0;
		Points[1] = Floor + Column.Out * 45.0;
		Points[2] = Points[3] = Points[1]; // the last one depends on what they do there
		return;
	}
	const FDoor& Door = Doors[Task.Site];
	const int32 Way = CityCalendar::Chance(0, Task.Home, 932) < 0.5f ? 0 : 1;
	const int32 Side = FVector::Dist2D(Door.Ends[Way], Door.Way[2]) > 1200.0 ? Way : 1 - Way;
	const bool bOut = Task.Kind == Leaves;
	Points[bOut ? 0 : 3] = Door.Way[0];
	Points[bOut ? 1 : 2] = Door.Way[1];
	Points[bOut ? 2 : 1] = Door.Way[2];
	Points[bOut ? 3 : 0] = Door.Ends[Side];
}

bool AHomePeople::CanSee(const FVector& Eye, const FVector& Ahead, const FVector& Feet) const
{
	const FVector Head = Feet + FVector(0.0, 0.0, 135.0), Way = Head - Eye;
	const double Far = Way.Size();
	if (Far > HomeLife::Watched || (Far > 150.0 && FVector::DotProduct(Way / Far, Ahead) < 0.5))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(HomePeople), false, this);
	if (const APlayerController* Controller = GetWorld()->GetFirstPlayerController())
	{
		Params.AddIgnoredActor(Controller->GetPawn());
	}
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByObjectType(Hit, Eye, Head, FCollisionObjectQueryParams(ECC_WorldStatic), Params) || Hit.bStartPenetrating;
}

void AHomePeople::Give(int32 Who, int32 Slot, UStaticMesh* Mesh, const TCHAR* Material, USceneComponent* To, const FVector& At, const FRotator& Turn, const FVector& Scale)
{
	UStaticMeshComponent* C = Things[Who * NumThings + Slot];
	C->EmptyOverrideMaterials();
	C->SetStaticMesh(Mesh);
	if (Material)
	{
		const FString Path = FString::Printf(TEXT("/Game/Art/Materials/MI_%s.MI_%s"), Material, Material);
		if (UMaterialInterface* Found = LoadObject<UMaterialInterface>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			C->SetMaterial(0, Found);
		}
	}
	if (C->GetAttachParent() != To)
	{
		C->AttachToComponent(To, FAttachmentTransformRules::KeepRelativeTransform);
	}
	C->SetRelativeLocationAndRotation(At, Turn);
	C->SetRelativeScale3D(Scale);
	C->SetVisibility(true);
}

void AHomePeople::Release(int32 Who)
{
	Guests[Who] = FGuest();
	for (int32 k = 0; k < NumThings; ++k)
	{
		Things[Who * NumThings + k]->SetStaticMesh(nullptr);
	}
	Places[Who]->SetVisibility(false, true);
}

void AHomePeople::Place(int32 Who, const FTask& Task, float S)
{
	Release(Who);
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour(), Dice = CityCalendar::Chance(Day.Index, Task.Home, 1100 + FMath::FloorToInt(Hour * HomeLife::Stay));
	FGuest& Guest = Guests[Who];
	FWalkingBody& Body = People[Who];
	Guest.Task = Task;
	{
		const int32 Face = Who % HomeLife::NumFaces, Again = Who / HomeLife::NumFaces;
		Body.Wear(Task.Kind == Balcony ? EWearer::Indoors : EWearer::Street, Face, (Face * 2 + Again * 3 + 1) % 8); // as in BeginPlay
	}
	Route(Task, Guest.Points);
	Places[Who]->SetVisibility(true, true);
	const FVector Hand(0.f, 0.f, -FWalkingBody::HandAt);
	if (Task.Kind == Balcony)
	{
		const FColumn& Column = Columns[Task.Site];
		const bool bEnters = S <= 0.f;
		const float Side = CityCalendar::Chance(Day.Index, Task.Home, 940) < 0.5f ? -1.f : 1.f, Some = CityCalendar::Chance(Day.Index, Task.Home, 941);
		const FVector Aside(-Column.Out.Y, Column.Out.X, 0.0), Floor = Guest.Points[1] - Column.Out * 45.0;
		if (Hour < 13.f && Dice < 0.3f)
		{
			Guest.Doing = Washing;
		}
		else if (!bEnters && Day.Month >= 4 && Day.Month <= 10 && Dice > 0.82f)
		{
			Guest.Doing = Waters;
		}
		else if ((Hour < 10.5f || (Hour > 13.f && Hour < 15.5f)) && Dice < 0.75f)
		{
			Guest.Doing = Coffee;
		}
		const float Outwards = Column.Out.Rotation().Yaw;
		float Shift = Side * (35.f + 50.f * Some), From = 72.f; // cm from the middle of the bay, from the wall
		Guest.Final = Outwards;
		switch (Guest.Doing)
		{
		case Washing:
			Shift = Side * 40.f * Some;
			break;
		case Waters: // the pot stands at the end of the balcony
			Shift = Side * 30.f;
			From = 62.f;
			Guest.Final = Outwards + Side * 66.f;
			Give(Who, 0, HomeLife::Model(TEXT("/Game/Art/Rooms/SM_Room_Plant_Small.SM_Room_Plant_Small")), nullptr, Root, Floor + Column.Out * 82.0 + Aside * (Side * 75.f), FRotator::ZeroRotator,
				FVector(1.3f));
			Give(Who, 3, Cylinder, TEXT("Metal_DarkGreen"), Places[Who], FVector::ZeroVector, FRotator::ZeroRotator, FVector(0.14f, 0.14f, 0.17f));
			Give(Who, 4, Cylinder, TEXT("Metal_DarkGreen"), Places[Who], FVector::ZeroVector, FRotator::ZeroRotator, FVector(0.025f, 0.025f, 0.24f));
			break;
		case Coffee:
			From = 68.f;
			Guest.Final = Outwards - Side * 18.f;
			Give(Who, 3, Cylinder, TEXT("Paint_White"), Places[Who], FVector::ZeroVector, FRotator::ZeroRotator, FVector(0.065f, 0.065f, 0.075f));
			break;
		default:
			break;
		}
		Guest.Points[3] = Floor + Column.Out * From + Aside * Shift;
		if (Guest.Doing == Washing)
		{
			static const TCHAR* const Linen[] = {TEXT("Cloth_White"), TEXT("Cloth_Sky"), TEXT("Cloth_Wine"), TEXT("Cloth_White"), TEXT("Cloth_Beige"), TEXT("Cloth_Green")};
			for (int32 k = 0; k < 3; ++k) // over the railing, one after the other
			{
				const float Long = 38.f + 20.f * CityCalendar::Chance(Day.Index, Task.Home, 950 + k), Wide = 34.f + 10.f * CityCalendar::Chance(Day.Index, Task.Home, 953 + k);
				Give(Who, k, Cube, Linen[int32(CityCalendar::Chance(Day.Index, Task.Home, 956 + k) * 6.f) % 6], Root,
					Floor + Column.Out * 112.5 + Aside * (Shift + 50.f * (k - 1)) + FVector(0.0, 0.0, Column.Rail - HomeLife::Slab - Long * 0.5f), FRotator(0.f, Outwards, 0.f),
					FVector(0.015f, Wide * 0.01f, Long * 0.01f));
				Things[Who * NumThings + k]->SetVisibility(!bEnters);
			}
		}
		Guest.Length = HomeLife::LengthOf(Guest.Points);
		Guest.Speed = 70.f;
		Guest.S = bEnters ? 0.f : Guest.Length;
		Guest.Since = bEnters ? 0.f : 1000.f;
		Guest.Yaw = bEnters ? Outwards : Guest.Final;
	}
	else
	{
		Guest.Length = HomeLife::LengthOf(Guest.Points);
		Guest.Speed = SpeedOf(Task.Home);
		Guest.S = S;
		FVector Dir = FVector::ForwardVector;
		HomeLife::PointAt(Guest.Points, S, Dir);
		Guest.Yaw = float(Dir.Rotation().Yaw);
		const HomeLife::EHousehold Sort = HomeLife::KindOf(Task.Home);
		const bool bWorks = !CityCalendar::IsFeast(Day) && Day.Weekday < 5;
		if (bWorks && Sort == HomeLife::EHousehold::Student)
		{
			Give(Who, 3, HomeLife::Model(TEXT("/Game/Art/Life/SM_Life_Backpack.SM_Life_Backpack")), nullptr, Body.Trunk, Body.BagFit().GetLocation(), FRotator::ZeroRotator, Body.BagFit().GetScale3D());
		}
		else if (bWorks && Sort == HomeLife::EHousehold::Old ? Task.Kind == Returns : bWorks && Task.Kind == Returns && Dice < 0.3f)
		{
			Guest.bBag = true;
			Give(Who, 3, HomeLife::Model(TEXT("/Game/Art/Life/SM_Life_Shopping.SM_Life_Shopping")), nullptr, Body.Lower[FWalkingBody::LeftArm], Hand, FRotator::ZeroRotator, FVector::OneVector);
		}
		else if (bWorks && Sort != HomeLife::EHousehold::Old && CityCalendar::Chance(0, Task.Home, 942) < 0.5f)
		{
			Guest.bBag = true;
			Give(Who, 3, HomeLife::Model(TEXT("/Game/Art/Life/SM_Life_Briefcase.SM_Life_Briefcase")), nullptr, Body.Lower[FWalkingBody::LeftArm], Hand, FRotator::ZeroRotator, FVector::OneVector);
		}
		Give(Who, 4, HomeLife::Model(TEXT("/Game/Art/Life/SM_Life_Umbrella.SM_Life_Umbrella")), nullptr, Places[Who], Body.Shoulder(false) + FVector(24.f, 0.f, -14.f), FRotator::ZeroRotator,
			FVector::OneVector);
		Things[Who * NumThings + 4]->SetVisibility(false);
	}
	// a shadow only in the street, where the others have one
	const bool bShadow = Task.Kind != Balcony;
	if (bool(Body.Trunk->CastShadow) != bShadow)
	{
		Body.Trunk->SetCastShadow(bShadow);
		for (int32 i = 0; i < Body.Limbs.Num(); ++i)
		{
			Body.Limbs[i]->SetCastShadow(bShadow);
			Body.Lower[i]->SetCastShadow(bShadow);
		}
	}
	Pose(Who, FVector::ZeroVector, 0.f);
}

void AHomePeople::Pose(int32 Who, const FVector& Me, float DeltaSeconds)
{
	FGuest& Guest = Guests[Who];
	FWalkingBody& Body = People[Who];
	FVector Dir = FRotator(0.f, Guest.Yaw, 0.f).Vector();
	FVector At = HomeLife::PointAt(Guest.Points, Guest.S, Dir);
	const bool bBalcony = Guest.Task.Kind == Balcony, bThere = bBalcony && !Guest.bBack && Guest.S >= Guest.Length;
	const bool bWalks = bBalcony ? !bThere : Guest.Speed > 0.f && Guest.S < Guest.Length;
	const float Wish = bThere ? Guest.Final : float((Guest.bBack ? -Dir : Dir).Rotation().Yaw);
	Guest.Yaw += FMath::Clamp(FMath::FindDeltaAngleDegrees(Guest.Yaw, Wish), -240.f * DeltaSeconds, 240.f * DeltaSeconds);
	if (!bBalcony)
	{
		const float FromHome = Guest.Task.Kind == Leaves ? Guest.S : Guest.Length - Guest.S;
		At.Z = FMath::Lerp(HomeLife::Doorstep, HomeLife::Sidewalk, FMath::SmoothStep(HomeLife::StepEnd, HomeLife::StepEnd + 25.f, FromHome));
	}
	Places[Who]->SetWorldLocationAndRotation(At, FRotator(0.f, Guest.Yaw, 0.f));
	const float Own = Clock * (0.8f + 0.05f * (Guest.Task.Home % 9)) + (Guest.Task.Home % 100) * 1.7f;
	UStaticMeshComponent* const Held = Things[Who * NumThings + 3];
	UStaticMeshComponent* const Second = Things[Who * NumThings + 4];
	if (!bBalcony)
	{
		Body.Swing(bWalks ? Guest.S : 0.f, bWalks ? 1.f : 0.f);
		const bool bWet = Weather->GetRainAmount() > 0.3f;
		if (Second->IsVisible() != bWet)
		{
			Second->SetVisibility(bWet);
		}
		if (Guest.bBag)
		{
			Body.Hold(FWalkingBody::LeftArm, FRotator(bWalks ? 4.f * FMath::Sin(Guest.S / 70.f * PI) : 0.f, 0.f, 3.f), 4.f);
		}
		if (bWet)
		{
			Body.Reach(FWalkingBody::RightArm, 24.f, 14.f);
		}
		else if (!bWalks) // looking for the keys, or at the watch before going on
		{
			Body.Reach(FWalkingBody::RightArm, 24.f + 2.f * FMath::Sin(Own * 4.f), 32.f + 3.f * FMath::Cos(Own * 3.f));
		}
		return;
	}
	const FColumn& Column = Columns[Guest.Task.Site];
	const float Rail = Column.Rail - HomeLife::Slab + 3.f, Front = HomeLife::RailOut - 72.f;
	if (!bThere)
	{
		Body.Swing(Guest.S, 0.6f);
	}
	else
	{
		const FVector To = Me - At;
		const float Aside = FMath::FindDeltaAngleDegrees(Guest.Yaw, float(To.Rotation().Yaw));
		const bool bWatches = Guest.Doing != Waters && Guest.Task.Home % 5 < 2 && To.Size2D() < 2000.0 && FMath::Abs(Aside) < 100.f;
		Guest.Turned = FMath::FInterpTo(Guest.Turned, bWatches ? FMath::Clamp(Aside, -16.f, 16.f) : 8.f * FMath::Sin(Own * 0.3f), DeltaSeconds, 2.f);
		switch (Guest.Doing)
		{
		case Waters:
		{
			const float Pour = FMath::SmoothStep(-0.3f, 0.3f, FMath::Sin(Own * 0.5f));
			HomeLife::Stand(Body, 14.f, 0.f);
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(20.f, 34.f, Pour), 44.f);
			break;
		}
		case Washing:
			HomeLife::Stand(Body, 9.f, Guest.Turned);
			HomeLife::Touch(Body, FWalkingBody::RightArm, Front + 2.f, Rail + 6.f + 6.f * FMath::Sin(Own * 1.6f));
			HomeLife::Touch(Body, FWalkingBody::LeftArm, Front + 2.f, Rail + 6.f + 6.f * FMath::Sin(Own * 1.6f + 1.2f));
			break;
		case Coffee:
		{
			const float Sip = FMath::SmoothStep(0.6f, 0.9f, FMath::Sin(Own * 0.7f));
			HomeLife::Stand(Body, 3.f, Guest.Turned);
			Body.Reach(FWalkingBody::RightArm, FMath::Lerp(28.f, 21.f, Sip), FMath::Lerp(26.f, -9.f, Sip));
			break;
		}
		default:
			HomeLife::Stand(Body, 12.f + 2.f * FMath::Sin(Own * 0.25f), Guest.Turned);
			HomeLife::Touch(Body, FWalkingBody::RightArm, Front, Rail);
			HomeLife::Touch(Body, FWalkingBody::LeftArm, Front, Rail);
			break;
		}
	}
	// what they hold stays upright, whatever the arm does
	if (Guest.Doing == Coffee || Guest.Doing == Waters)
	{
		const FVector Palm = Places[Who]->GetComponentTransform().InverseTransformPosition(
			Body.Lower[FWalkingBody::RightArm]->GetComponentTransform().TransformPosition(FVector(0.f, 0.f, -FWalkingBody::HandAt * Body.GetSize())));
		if (Guest.Doing == Coffee)
		{
			Held->SetRelativeLocation(Palm + FVector(4.f, 0.f, 2.f));
		}
		else
		{
			const FRotator Tilt(bThere ? -30.f : 0.f, 0.f, 0.f); // the spout goes down
			Held->SetRelativeLocationAndRotation(Palm + Tilt.RotateVector(FVector(3.f, 0.f, -12.f)), Tilt);
			Second->SetRelativeLocationAndRotation(Palm + Tilt.RotateVector(FVector(18.f, 0.f, -8.f)), Tilt + FRotator(-50.f, 0.f, 0.f));
		}
	}
}

void AHomePeople::Move(int32 Who, const FVector& Me, const FVector& Eye, const FVector& Ahead, float DeltaSeconds)
{
	FGuest& Guest = Guests[Who];
	if (Guest.bInside)
	{
		return; // Look takes away what they left
	}
	if (Guest.Task.Kind == Balcony)
	{
		const float Step = Guest.Speed * DeltaSeconds;
		if (Guest.bBack)
		{
			Guest.S -= Step;
			if (Guest.S <= 0.f)
			{
				Guest.bInside = true;
				Places[Who]->SetVisibility(false, true);
				return;
			}
		}
		else if (Guest.S < Guest.Length)
		{
			Guest.S = FMath::Min(Guest.Length, Guest.S + Step);
		}
		else
		{
			Guest.Since += DeltaSeconds;
			for (int32 k = 0; k < 3 && Guest.Doing == Washing; ++k)
			{
				UStaticMeshComponent* Cloth = Things[Who * NumThings + k];
				if (!Cloth->IsVisible() && Guest.Since > 3.f + 6.f * k)
				{
					Cloth->SetVisibility(true);
				}
			}
		}
	}
	else if (Guest.S < Guest.Length)
	{
		// nobody walks through a closed door under the player's nose: they stand there, looking for the keys
		const float AtDoor = Guest.Length - HomeLife::Behind - HomeLife::Before;
		const bool bWaits = Guest.Task.Kind == Returns && Guest.S >= AtDoor && Guest.S < AtDoor + 20.f && FVector::Dist(Eye, Guest.Points[2]) < HomeLife::DoorWatched &&
			CanSee(Eye, Ahead, Guest.Points[2]);
		Guest.Speed = bWaits ? 0.f : SpeedOf(Guest.Task.Home);
		// who walks behind somebody keeps a step away; of two at the same point the second waits
		const FVector Mine = Places[Who]->GetComponentLocation(), Way = Places[Who]->GetForwardVector();
		for (int32 i = 0; i < NumPeople; ++i)
		{
			const EKind Kind = Guests[i].Task.Kind;
			const FVector To = Places[i]->GetComponentLocation() - Mine;
			const double Front = FVector::DotProduct(To, Way);
			if (i != Who && (Kind == Leaves || Kind == Returns) && To.SizeSquared2D() < FMath::Square(95.0) && FVector::DotProduct(Places[i]->GetForwardVector(), Way) > 0.3 &&
				(Front > 8.0 || (Front > -8.0 && i < Who)))
			{
				Guest.Speed *= 0.25f;
				break;
			}
		}
		Guest.S = FMath::Min(Guest.Length, Guest.S + Guest.Speed * DeltaSeconds);
		if (Guest.S >= Guest.Length && Guest.Task.Kind == Returns)
		{
			Release(Who); // behind the door
			return;
		}
	}
	if (Guest.Task.Kind != Balcony || FVector::Dist(Places[Who]->GetComponentLocation(), Eye) < HomeLife::Animated)
	{
		Pose(Who, Me, DeltaSeconds);
	}
}

void AHomePeople::Look(const FVector& Me, const FVector& Eye, const FVector& Ahead)
{
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour(), Share = Mood();
	// after a jump in time or place everything may change at once
	const bool bAll = Day.Index != SeenDay || FMath::Abs(Hour - SeenHour) > 0.2f || FVector::Dist(Eye, SeenEye) > 1500.0;
	SeenDay = Day.Index;
	SeenHour = Hour;
	SeenEye = Eye;

	// who is out near the player: first the ones in the street
	TArray<FTask> Walking, Wanted;
	TMap<int32, float> Progress; // by key, of who walks
	const FIntPoint Mid = HomeLife::CellAt(Me);
	const int32 Rings = int32(FMath::CeilToInt(HomeLife::Nearby / HomeLife::CellSize));
	for (int32 dx = -Rings; dx <= Rings; ++dx)
	{
		for (int32 dy = -Rings; dy <= Rings; ++dy)
		{
			if (const TArray<int32>* Some = Share > 0.f ? ColumnCells.Find(Mid + FIntPoint(dx, dy)) : nullptr)
			{
				for (const int32 Site : *Some)
				{
					const FColumn& Column = Columns[Site];
					for (int32 Floor = 0; Floor < Column.Floors; ++Floor)
					{
						const double Far = FVector::Dist(Column.Foot + FVector(0.0, 0.0, Floor * Column.Rise), Me);
						if (Far < HomeLife::Nearby && IsOnBalcony(Column.First + Floor, Share))
						{
							FTask& Task = Wanted.AddDefaulted_GetRef();
							Task.Kind = Balcony;
							Task.Home = Column.First + Floor;
							Task.Site = Site;
							Task.Floor = Floor;
							Task.Far = Far;
						}
					}
				}
			}
			if (const TArray<int32>* Some = DoorCells.Find(Mid + FIntPoint(dx, dy)))
			{
				for (const int32 Site : *Some)
				{
					for (int32 k = 0; k < Doors[Site].Num; ++k)
					{
						for (const EKind Kind : {Leaves, Returns})
						{
							float S = 0.f;
							if (!IsUnderWay(Doors[Site].First + k, Kind, S))
							{
								continue;
							}
							FTask Task;
							Task.Kind = Kind;
							Task.Home = Doors[Site].First + k;
							Task.Site = Site;
							FVector Points[4], Dir = FVector::ForwardVector;
							Route(Task, Points);
							Task.Far = FVector::Dist(HomeLife::PointAt(Points, S, Dir), Me);
							if (S < HomeLife::LengthOf(Points) - 50.f && Task.Far < HomeLife::Nearby)
							{
								Walking.Add(Task);
								Progress.Add(Task.Key(), S);
							}
						}
					}
				}
			}
		}
	}
	auto Nearer = [](const FTask& A, const FTask& B) { return A.Far != B.Far ? A.Far < B.Far : A.Key() < B.Key(); };
	Walking.Sort(Nearer);
	Wanted.Sort(Nearer);
	Walking.SetNum(FMath::Min(Walking.Num(), MostWalking));
	Wanted.SetNum(FMath::Min(Wanted.Num(), NumPeople - Walking.Num()));
	Wanted.Append(Walking);
	TSet<int32> Missing;
	for (const FTask& Task : Wanted)
	{
		Missing.Add(Task.Key());
	}

	for (int32 i = 0; i < NumPeople; ++i)
	{
		FGuest& Guest = Guests[i];
		if (Guest.Task.Kind == None)
		{
			continue;
		}
		const bool bBalcony = Guest.Task.Kind == Balcony;
		const bool bSeen = !bAll && CanSee(Eye, Ahead, bBalcony ? Guest.Points[3] : Places[i]->GetComponentLocation());
		if (Missing.Contains(Guest.Task.Key()) && !Guest.bInside && !(bAll && !bBalcony))
		{
			Missing.Remove(Guest.Task.Key());
			Guest.bBack = false;
		}
		else if (!bSeen)
		{
			Release(i);
		}
		else
		{
			Missing.Remove(Guest.Task.Key());
			Guest.bBack = bBalcony; // back into the room; who is in the street goes on
		}
	}
	for (const FTask& Task : Wanted)
	{
		if (!Missing.Contains(Task.Key()))
		{
			continue;
		}
		FVector Points[4], Dir = FVector::ForwardVector;
		Route(Task, Points);
		float S = 1.f;
		if (Task.Kind == Balcony)
		{
			S = !bAll && CanSee(Eye, Ahead, Points[1]) ? 0.f : 1.f; // out of the window, or there already
		}
		else
		{
			S = Progress[Task.Key()];
			const bool bBehind = Task.Kind == Leaves && S < HomeLife::Behind - 20.f;
			if (!bAll && (bBehind ? FVector::Dist(Eye, Points[1]) < HomeLife::DoorWatched && CanSee(Eye, Ahead, Points[1]) : CanSee(Eye, Ahead, HomeLife::PointAt(Points, S, Dir))))
			{
				continue;
			}
		}
		// always the same face when it is free, else somebody of the same age
		const int32 Face = HomeLife::LookFor(Task.Home), First = int32(CityCalendar::Chance(0, Task.Home, 960) * NumPeople);
		int32 Best = INDEX_NONE, Likeness = -1;
		for (int32 k = 0; k < NumPeople; ++k)
		{
			const int32 Who = (First + k) % NumPeople, Theirs = Who % HomeLife::NumFaces;
			const int32 Like = Theirs == Face ? 2 : FWalkingBody::IsOld(Theirs) == FWalkingBody::IsOld(Face) ? 1 : 0;
			if (Guests[Who].Task.Kind == None && Like > Likeness)
			{
				Best = Who;
				Likeness = Like;
			}
		}
		if (Best == INDEX_NONE)
		{
			break;
		}
		Place(Best, Task, S);
	}
}

void AHomePeople::Tick(float DeltaSeconds)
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
	FVector Eye;
	FRotator Turn;
	Controller->GetPlayerViewPoint(Eye, Turn);
	const FVector Ahead = Turn.Vector();
	Clock += DeltaSeconds;
	if (Clock >= NextLook)
	{
		NextLook = Clock + 0.3f;
		Look(Me, Eye, Ahead);
	}
	for (int32 i = 0; i < NumPeople; ++i)
	{
		if (Guests[i].Task.Kind != None)
		{
			Move(i, Me, Eye, Ahead, FMath::Min(DeltaSeconds, 0.1f));
		}
	}
}

int32 AHomePeople::GetShown(int32 Kind) const
{
	int32 N = 0;
	for (const FGuest& Guest : Guests)
	{
		N += Guest.Task.Kind != None && !Guest.bInside && (Kind == 0 || int32(Guest.Task.Kind) == Kind);
	}
	return N;
}

FVector AHomePeople::FindShown(int32 Kind, FVector Near, FVector& Forward) const
{
	double Least = 1e12;
	FVector Found = FVector::ZeroVector;
	for (int32 i = 0; i < Guests.Num(); ++i)
	{
		const FVector At = Places[i]->GetComponentLocation();
		if (Guests[i].Task.Kind != None && !Guests[i].bInside && (Kind == 0 || int32(Guests[i].Task.Kind) == Kind) && FVector::Dist(At, Near) < Least)
		{
			Least = FVector::Dist(At, Near);
			Found = At;
			Forward = Places[i]->GetForwardVector();
		}
	}
	return Found;
}

int32 AHomePeople::CountOut(int32 Kind) const
{
	int32 N = 0;
	if (!Weather)
	{
		return 0;
	}
	const float Share = Mood();
	for (const FColumn& Column : Columns)
	{
		for (int32 Floor = 0; Floor < Column.Floors && (Kind == 0 || Kind == int32(Balcony)); ++Floor)
		{
			N += IsOnBalcony(Column.First + Floor, Share);
		}
	}
	for (int32 Site = 0; Site < Doors.Num(); ++Site)
	{
		for (int32 k = 0; k < Doors[Site].Num; ++k)
		{
			for (const EKind One : {Leaves, Returns})
			{
				float S = 0.f;
				if ((Kind == 0 || Kind == int32(One)) && IsUnderWay(Doors[Site].First + k, One, S))
				{
					FTask Task;
					Task.Kind = One;
					Task.Home = Doors[Site].First + k;
					Task.Site = Site;
					FVector Points[4];
					Route(Task, Points);
					N += S < HomeLife::LengthOf(Points);
				}
			}
		}
	}
	return N;
}
