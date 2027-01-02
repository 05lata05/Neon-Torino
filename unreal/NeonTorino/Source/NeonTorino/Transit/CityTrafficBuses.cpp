#include "CityTrafficParts.h"

#include "City/Texts.h"
#include "NeonTorinoPlayerController.h"
#include "City/CityCalendar.h"
#include "City/CityWeather.h"
#include "Player/OnFootPlayer.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Player/DeliverySystem.h"

namespace
{
	// the bus of art/tools/build_vehicles.py, cm from its pivot
	constexpr float BusDoors[] = {455.f, -5.f, -455.f};   // middle of the double doors, on its right side
	constexpr float BusSide = 127.5f, LeafHinge = 121.4f, LeafWidth = 62.f, DoorBottom = 36.f;
	constexpr int32 BusTicket = 2; // euros
	// art/tools/build_bus.py: forward, right, floor (cm), 1 looking forward, -1 back; the driver first
	struct FBusSeat
	{
		float X, Y, Floor, Way, Seat;
	};
	const FBusSeat BusSeats[] = {{441.f, -74.f, 66.f, 1.f, 46.f}, {98.f, -50.f, 36.f, 1.f, 44.f}, {200.f, -95.f, 36.f, -1.f, 44.f}, {175.f, 95.f, 36.f, 1.f, 44.f}, {-138.f, -95.f, 36.f, 1.f, 44.f},
		{-140.f, 50.f, 36.f, 1.f, 44.f}, {-275.f, -50.f, 62.f, 1.f, 44.f}};
}

using namespace CityTrafficParts;

bool ACityTraffic::OpenDoor(const FVector& Near, FVector& At, FVector& In) const
{
	double Least = 1e12;
	for (const FTrafficCar& Car : Cars)
	{
		if (!Car.bBus || Car.Edge == INDEX_NONE || Car.WreckedAt >= 0.f || Car.DoorOpen < 0.6f || Car.Halt < DoorTime)
		{
			continue; // not when they are about to close
		}
		for (const float X : BusDoors)
		{
			const FVector Door = Car.Body->GetComponentTransform().TransformPositionNoScale(FVector(X, BusSide + 60.f, 0.f));
			if (FVector::DistSquared2D(Door, Near) < Least)
			{
				Least = FVector::DistSquared2D(Door, Near);
				At = Door;
				In = -Car.Body->GetRightVector();
			}
		}
	}
	return Least < 1e12;
}

void ACityTraffic::ReadStops(const FCityData& Data)
{
	// a bus cannot turn round: ways that end in a narrow street or at the edge of the map are not for it
	for (bool bChanged = true; bChanged;)
	{
		bChanged = false;
		for (FEdge& Edge : Edges)
		{
			if (Edge.bBus && !Nodes[Edge.To].Out.ContainsByPredicate([&](int32 Out) { return Edges[Out].bBus && Edges[Out].To != Edge.From; }))
			{
				Edge.bBus = false;
				bChanged = true;
			}
		}
	}
	int32 Ways = 0, Stops = 0;
	for (const FEdge& Edge : Edges)
	{
		Ways += Edge.bBus;
	}
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("busStops")))
	{
		const TSharedPtr<FJsonObject>* Stop = nullptr;
		double E = 0, S = 0;
		if (!V->TryGetObject(Stop) || !FCityData::ReadPoint((*Stop)->TryGetField(TEXT("position")), E, S))
		{
			continue;
		}
		const FVector W = Data.ToWorld(E, S);
		int32 Best = INDEX_NONE;
		double BestSide = 1400.0, BestAlong = 0.0;
		for (int32 i = 0; i < Edges.Num(); ++i)
		{
			const FEdge& Edge = Edges[i];
			const FVector2D To = FVector2D(W.X, W.Y) - Edge.A;
			const double Along = FVector2D::DotProduct(To, Edge.Dir), Side = Edge.Dir.X * To.Y - Edge.Dir.Y * To.X; // positive: on the right
			if (Edge.bBus && Side > 0.0 && Side < BestSide && Along > Edge.Trim + 300.0 && Along < Edge.Length - Edge.Trim)
			{
				Best = i;
				BestSide = Side;
				BestAlong = Along;
			}
		}
		if (Best != INDEX_NONE)
		{
			Edges[Best].Stops.Add(float(BestAlong));
			Edges[Best].bBusy = true;
			++Stops;
		}
	}
	for (FEdge& Edge : Edges)
	{
		Edge.Stops.Sort();
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: buses can use %d edges of %d, with %d stops"), Ways, Edges.Num(), Stops);
}

void ACityTraffic::ReadBusLines(const FCityData& Data)
{
	FCityData File;
	const TSharedPtr<FJsonObject>* Graph = nullptr;
	if (!File.Load(GetWorld(), BusLinesFile, Data.AxisMode) || !File.Root->TryGetObjectField(TEXT("roadGraph"), Graph))
	{
		return;
	}
	double NumNodes = 0, NumEdges = 0;
	(*Graph)->TryGetNumberField(TEXT("nodes"), NumNodes);
	(*Graph)->TryGetNumberField(TEXT("edges"), NumEdges);
	if (int32(NumNodes) != Nodes.Num() || int32(NumEdges) != Data.Array(TEXT("roadGraph"), TEXT("edges")).Num())
	{
		UE_LOG(LogCityTraffic, Warning, TEXT("Traffic: %s is of another road graph, buses wander (run python tools/bus_lines.py)"), *BusLinesFile);
		return;
	}
	TMap<FIntPoint, int32> Between;
	for (int32 i = 0; i < Edges.Num(); ++i)
	{
		Between.FindOrAdd(FIntPoint(Edges[i].From, Edges[i].To), i);
	}
	for (const TSharedPtr<FJsonValue>& V : File.Array(TEXT("lines")))
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		const TSharedPtr<FJsonObject>* Hours = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Path = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Halts = nullptr;
		if (!V->TryGetObject(Object) || !(*Object)->TryGetArrayField(TEXT("nodes"), Path) || !(*Object)->TryGetArrayField(TEXT("stops"), Halts) ||
			!(*Object)->TryGetObjectField(TEXT("hours"), Hours))
		{
			continue;
		}
		FBusLine BusLine;
		(*Object)->TryGetStringField(TEXT("ref"), BusLine.Number);
		(*Object)->TryGetStringArrayField(TEXT("sign"), BusLine.Terminus);
		float Along = 0.f;
		bool bWhole = Path->Num() > 2;
		for (int32 k = 0; k + 1 < Path->Num() && bWhole; ++k)
		{
			const int32* Edge = Between.Find(FIntPoint(int32((*Path)[k]->AsNumber()), int32((*Path)[k + 1]->AsNumber())));
			bWhole = Edge != nullptr;
			if (Edge)
			{
				BusLine.Steps.Add(*Edge);
				BusLine.Begins.Add(Along);
				Along += Edges[*Edge].Length;
			}
		}
		if (!bWhole)
		{
			UE_LOG(LogCityTraffic, Warning, TEXT("Traffic: the path of bus line %s is broken, left out"), *BusLine.Number);
			continue;
		}
		for (const TSharedPtr<FJsonValue>& H : *Halts)
		{
			double At = 0, Metres = 0;
			if (FCityData::ReadPoint(H, At, Metres) && BusLine.Begins.IsValidIndex(int32(At)))
			{
				BusLine.Stops.Add(BusLine.Begins[int32(At)] + float(Metres) * 100.f);
				const TArray<TSharedPtr<FJsonValue>>& Row = H->AsArray();
				BusLine.StopNames.Add(Row.Num() > 2 ? Row[2]->AsString() : FString());
			}
		}
		const TCHAR* Kinds[] = {TEXT("weekday"), TEXT("saturday"), TEXT("sunday")};
		for (int32 k = 0; k < 3; ++k)
		{
			BusLine.Hours[k] = FCityData::ReadPolyline((*Hours)->TryGetField(Kinds[k]));
		}
		BusLines.Add(MoveTemp(BusLine));
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d bus lines and directions"), BusLines.Num());
}

void ACityTraffic::FindRunning(TArray<int32>& Out) const
{
	float Hour = 12.f;
	int32 Today = 0, Yesterday = 0; // kinds of day, as in FBusLine::Hours
	if (ACityWeather* const Weather = FindSystem<ACityWeather>(GetWorld()))
	{
		auto Kind = [](const FCityDay& Day) { return CityCalendar::IsFeast(Day) ? 2 : Day.Weekday == 5 ? 1 : 0; };
		Hour = Weather->GetHour();
		Today = Kind(Weather->GetDay());
		Yesterday = Kind(CityCalendar::Get((Weather->GetDayIndex() + CityCalendar::Days - 1) % CityCalendar::Days));
	}
	for (int32 i = 0; i < BusLines.Num(); ++i)
	{
		auto Within = [&](int32 Kind, float At)
		{
			return BusLines[i].Hours[Kind].ContainsByPredicate([At](const FVector2D& Span) { return At >= Span.X && At < Span.Y; });
		};
		if (Within(Today, Hour) || Within(Yesterday, Hour + 24.f))
		{
			Out.Add(i);
		}
	}
}

int32 ACityTraffic::NextOf(const FTrafficCar& Car)
{
	if (Car.bPolice)
	{
		return ChooseChase(Car.Edge);
	}
	if (Car.Line != INDEX_NONE && BusLines[Car.Line].Steps.IsValidIndex(Car.Step + 1))
	{
		return BusLines[Car.Line].Steps[Car.Step + 1];
	}
	return ChooseNext(Car.Edge, Car.bBus);
}

float ACityTraffic::AlongLine(const FTrafficCar& Car) const
{
	const FEdge& Edge = Edges[Car.Edge];
	const float Begin = BusLines[Car.Line].Begins[Car.Step] + Edge.Trim;
	if (!Car.bTurning || Car.Next == INDEX_NONE)
	{
		return Begin + Car.S;
	}
	// the curve stands for what was cut off the two edges
	const FEdge& NextEdge = Edges[Car.Next];
	FVector2D A, B, NA, NB;
	LaneOf(Car.Edge, Car.Lane, A, B);
	LaneOf(Car.Next, Car.Lane, NA, NB);
	const float Length = CurveLength(B, Corner(B, Edge.Dir, NA, NextEdge.Dir), NA);
	return Begin + Edge.Length - 2.f * Edge.Trim + FMath::Min(1.f, Car.S / Length) * (Edge.Trim + NextEdge.Trim);
}

void ACityTraffic::MakeBusParts(FTrafficCar& Car)
{
	auto Hang = [this, &Car](UStaticMesh* Mesh)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Car.Body);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return C;
	};
	if (UStaticMesh* Leaf = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Vehicles/SM_GTT_Bus_Leaf.SM_GTT_Bus_Leaf")))
	{
		for (const float X : BusDoors)
		{
			for (const float Side : {-1.f, 1.f})
			{
				UStaticMeshComponent* C = Hang(Leaf);
				C->SetRelativeLocation(FVector(X + Side * LeafWidth, LeafHinge, DoorBottom)); // on its hinge
				C->SetRelativeScale3D(FVector(-Side, 1.f, 1.f));
				C->RegisterComponent();
				Car.Leaves.Add(C);
			}
		}
	}
	for (const FBusSeat& Seat : BusSeats)
	{
		USceneComponent* C = NewObject<USceneComponent>(this);
		C->SetupAttachment(Car.Body);
		C->SetMobility(EComponentMobility::Movable);
		C->SetRelativeLocationAndRotation(FVector(Seat.X, Seat.Y, Seat.Floor), FRotator(0.f, Seat.Way > 0.f ? 0.f : 180.f, 0.f));
		C->RegisterComponent();
		const int32 Who = Car.Seats.Add(C);
		FWalkingBody& Person = Car.Aboard.AddDefaulted_GetRef();
		if (!Person.Build(this, C, Random.RandRange(0, FWalkingBody::NumLooks - 1), 0.f, Random.RandRange(0, 7)))
		{
			continue; // the models are not imported yet
		}
		Person.Sit(Seat.Seat, 4.f);
		for (const int32 Hand : {FWalkingBody::RightArm, FWalkingBody::LeftArm})
		{
			Person.Reach(Hand, Who == 0 ? 42.f : 34.f, Who == 0 ? 36.f : 40.f); // the wheel; the knees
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
	Car.Lamp = NewObject<UPointLightComponent>(this);
	Car.Lamp->SetupAttachment(Car.Body);
	Car.Lamp->SetMobility(EComponentMobility::Movable);
	Car.Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Car.Lamp->SetLightColor(FLinearColor(1.f, 0.96f, 0.9f));
	Car.Lamp->SetAttenuationRadius(750.f);
	Car.Lamp->SetSourceLength(500.f);
	Car.Lamp->SetCastShadows(false);
	Car.Lamp->SetRelativeLocationAndRotation(FVector(0.f, 0.f, 215.f), FRotator::ZeroRotator);
	Car.Lamp->SetIntensity(0.f);
	Car.Lamp->RegisterComponent();

	// amber letters on the dark displays of the model, which lean back a little
	UMaterialInterface* Letters = ACityWeather::Letters();
	auto Text = [&](const FVector& At, const FRotator& Turn)
	{
		UTextRenderComponent* C = NewObject<UTextRenderComponent>(this);
		C->SetupAttachment(Car.Body);
		C->SetRelativeLocationAndRotation(At, Turn);
		C->SetHorizontalAlignment(EHTA_Center);
		C->SetVerticalAlignment(EVRTA_TextCenter);
		C->SetTextRenderColor(FColor(255, 140, 20));
		if (Letters)
		{
			C->SetTextMaterial(Letters);
		}
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCullDistance(10000.f);
		C->RegisterComponent();
		Car.Sign.Add(C);
	};
	const FRotator Front(3.f, 0.f, 0.f), Back(1.f, 180.f, 0.f);
	Text(FVector(595.f, 54.f, 263.f), Front); // on the left of who looks at it
	Text(FVector(595.f, -21.f, 263.f), Front);
	Text(FVector(595.f, -21.f, 263.f), Front);
	Text(FVector(-600.f, 0.f, 270.f), Back);
}

void ACityTraffic::WriteSign(FTrafficCar& Car)
{
	if (Car.Sign.Num() < 4)
	{
		return;
	}
	auto Write = [](UTextRenderComponent* C, const FString& Words, float Size, float Widest)
	{
		C->SetText(FText::FromString(Words));
		C->SetWorldSize(Size);
		C->SetXScale(1.f);
		const float Width = float(C->GetTextLocalSize().Y);
		if (Width > Widest)
		{
			C->SetXScale(Widest / Width);
		}
	};
	FString Number;
	TArray<FString> Rows;
	if (Car.Line != INDEX_NONE)
	{
		Number = BusLines[Car.Line].Number;
		Rows = BusLines[Car.Line].Terminus;
	}
	else if (!BusLines.IsEmpty())
	{
		Rows.Add(TEXT("FUORI"));
		Rows.Add(TEXT("SERVIZIO"));
	}
	Rows.SetNum(2);
	const bool bTwo = !Rows[1].IsEmpty();
	Write(Car.Sign[0], Number, 24.f, 38.f);
	Write(Car.Sign[1], Rows[0], bTwo ? 12.f : 17.f, 104.f);
	Write(Car.Sign[2], Rows[1], 12.f, 104.f);
	Write(Car.Sign[3], Number, 19.f, 60.f);
	Car.Sign[1]->SetRelativeLocation(FVector(bTwo ? 594.7f : 595.f, -21.f, bTwo ? 269.f : 263.f));
	Car.Sign[2]->SetRelativeLocation(FVector(595.3f, -21.f, 257.f));
}

void ACityTraffic::MoveDoors(FTrafficCar& Car, float Open)
{
	Car.DoorOpen = Open;
	const float Turn = 86.f * FMath::SmoothStep(0.f, 1.f, Open);
	for (int32 k = 0; k < Car.Leaves.Num(); ++k)
	{
		Car.Leaves[k]->SetRelativeRotation(FRotator(0.f, k % 2 ? Turn : -Turn, 0.f)); // inwards
	}
}

void ACityTraffic::FillBus(FTrafficCar& Car)
{
	float Full = 0.55f;
	if (ACityWeather* const Weather = FindSystem<ACityWeather>(GetWorld()))
	{
		const float Hour = Weather->GetHour();
		Full = Hour < 6.5f || Hour > 21.f ? 0.25f : (Hour > 7.f && Hour < 9.f) || (Hour > 17.f && Hour < 19.f) ? 0.9f : 0.55f;
	}
	for (int32 k = 1; k < Car.Seats.Num(); ++k)
	{
		if (Car.Line == INDEX_NONE || Random.FRand() > Full)
		{
			Car.Seats[k]->SetVisibility(false, true);
		}
	}
}

FVector ACityTraffic::FindOpenDoor(const FVector& Near) const
{
	FVector Best = FVector::ZeroVector;
	for (const FTrafficCar& Car : Cars)
	{
		if (!Car.bBus || Car.Edge == INDEX_NONE || Car.WreckedAt >= 0.f || Car.DoorOpen < 0.6f)
		{
			continue;
		}
		for (const float X : BusDoors)
		{
			const FVector At = Car.Body->GetComponentTransform().TransformPositionNoScale(FVector(X, BusSide + 60.f, 0.f));
			if (Best.IsZero() || FVector::DistSquared(At, Near) < FVector::DistSquared(Best, Near))
			{
				Best = At;
			}
		}
	}
	return Best;
}

bool ACityTraffic::Board(AOnFootPlayer* Person)
{
	const FVector At = Person->GetActorLocation(), Door = FindOpenDoor(At);
	if (Door.IsZero() || Person->HasFainted() || FVector::Dist2D(Door, At) > 190.0 || FMath::Abs(Door.Z - At.Z) > 250.0)
	{
		return false;
	}
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		if (!Cars[i].bBus || Cars[i].Edge == INDEX_NONE || Cars[i].DoorOpen < 0.6f)
		{
			continue;
		}
		const FVector Local = Cars[i].Body->GetComponentTransform().InverseTransformPositionNoScale(Door);
		if (FMath::Abs(Local.X) < 600.0 && FMath::Abs(Local.Y) < 250.0)
		{
			Ridden = i;
			Person->Board(Cars[i].Body, FVector(Local.X, 0.0, DoorBottom), -440.f, 420.f);
			if (ADeliverySystem* const Purse = FindSystem<ADeliverySystem>(GetWorld()))
			{
				Purse->Pay(BusTicket);
			}
			return true;
		}
	}
	return false;
}

bool ACityTraffic::Alight(AOnFootPlayer* Person)
{
	if (!Cars.IsValidIndex(Ridden))
	{
		return false;
	}
	FTrafficCar& Car = Cars[Ridden];
	if (Car.DoorOpen < 0.6f && Car.WreckedAt < 0.f)
	{
		return false;
	}
	float Door = BusDoors[0];
	for (const float X : BusDoors)
	{
		Door = FMath::Abs(X - Person->GetPlace().X) < FMath::Abs(Door - Person->GetPlace().X) ? X : Door;
	}
	const FTransform Place = Car.Body->GetComponentTransform();
	Ridden = INDEX_NONE;
	Person->Alight(Place.TransformPositionNoScale(FVector(Door, BusSide + 75.f, 0.f)) + FVector(0.0, 0.0, 125.0), Place.Rotator().Yaw + 90.f);
	return true;
}

FString ACityTraffic::GetNextStop() const
{
	if (!Cars.IsValidIndex(Ridden) || Cars[Ridden].Line == INDEX_NONE)
	{
		return FString();
	}
	const FTrafficCar& Car = Cars[Ridden];
	const TArray<FString>& Names = BusLines[Car.Line].StopNames;
	const int32 Stop = Car.Halt > 0.f || Car.DoorOpen > 0.f ? Car.Served : Car.Served + 1; // while it halts: this one
	return Names.IsValidIndex(Stop) ? Names[Stop] : FString();
}

FString ACityTraffic::GetWords(bool bItalian) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const AOnFootPlayer* Person = Controller ? Cast<AOnFootPlayer>(Controller->GetPawn()) : nullptr;
	if (!Person)
	{
		return FString();
	}
	auto Name = [this](const FTrafficCar& Car) { return Car.Line == INDEX_NONE ? FString() : BusLines[Car.Line].Number + TEXT("  ") + FString::Join(BusLines[Car.Line].Terminus, TEXT(" ")); };
	if (Person->IsRiding() && Cars.IsValidIndex(Ridden))
	{
		const FTrafficCar& Car = Cars[Ridden];
		const FString Stop = GetNextStop();
		FString Words = Car.Line == INDEX_NONE ? FString(Texts::EndOfTheLine(bItalian)) : Name(Car);
		const bool bOpen = Car.DoorOpen >= 0.6f || Car.WreckedAt >= 0.f;
		if (!Stop.IsEmpty())
		{
			const bool bHere = Car.Halt > 0.f || Car.DoorOpen > 0.f;
			Words += (bHere ? FString(Texts::Stop(bItalian)) : FString(Texts::NextStop(bItalian))) + Stop;
		}
		return bOpen ? Words + Texts::GetOffKey(bItalian) : Words;
	}
	if (Person->IsRiding())
	{
		return FString(); // in a tram
	}
	const FVector At = Person->GetActorLocation(), Door = FindOpenDoor(At);
	if (Door.IsZero() || FVector::Dist2D(Door, At) > 190.0)
	{
		return FString();
	}
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.bBus && Car.DoorOpen >= 0.6f && FVector2D::Distance(Car.Middle, FVector2D(Door.X, Door.Y)) < 700.0)
		{
			return Texts::TakeBusKey(bItalian) + Name(Car) + FString::Printf(TEXT(" (%d \u20AC)"), BusTicket);
		}
	}
	return FString();
}
