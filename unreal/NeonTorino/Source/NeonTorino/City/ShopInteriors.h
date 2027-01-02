// The shops one can enter: furniture, shopkeepers, light and what one can buy, from unreal/import/santa_rita_shops.json (written by
// tools/shop_interiors.mjs, which holds the rules of what stands where). The rooms themselves (floor, walls, panes) are the `Shops`
// meshes of the exported city, the fronts are pieces of City/FacadeKit.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem. The furniture is drawn as instances, up to DrawDistance. People and
// lights are few and move to the shops nearest to the player.
//
// Each shop opens and closes by the hour and the day (ShopHours): a closed one has its shutter down, no light and nobody inside. The hours
// follow the custom of Turin: lunch break, closed on Sunday, on Monday morning what is not food, supermarkets all day long, bars from
// early morning with a day of rest, small shops on holiday around Ferragosto.
//
// Customers look at a few shelves, queue at the till, pay and go out; after a while somebody else comes in: the passers-by of City/CityPeople
// who go into the shop nearest to the player become its customers, and the ones who go out are passers-by again. The player waits for their turn
// behind those who were there before.
//
// In a shop with shelves F also takes what one is looking at: it goes in the basket and is paid at the till. These shops have real names, so
// there is no stealing: what is not paid goes back to its place when one walks out.
//
// Public services: the emergency room where one wakes up, and where one can be seen to; the police stations, where one is let go after
// an arrest, or can settle with the police before it.
//
// Real data: which shops there are, names, categories, places. Invented details: the furniture, the people, what is sold and its price;
// the customers at the tables and between the shelves; the hours of each shop, which are not the real ones.
#pragma once

#include "City/CityCalendar.h"
#include "City/WalkingBody.h"
#include "City/CityData.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShopInteriors.generated.h"

class ACityWeather;
class ADeliverySystem;
class UHierarchicalInstancedStaticMeshComponent;

namespace ShopHours
{
	// opening hours of a day: up to two spells; false: closed all day
	bool Of(const FString& Sells, bool bBig, int32 Shop, const FCityDay& Day, FVector2D& Morning, FVector2D& Afternoon);
	bool IsOpen(const FString& Sells, bool bBig, int32 Shop, const FCityDay& Day, float Hour);
}
class UPointLightComponent;

// somebody who walks between the shelves, stops and looks
struct FShopper
{
	FVector2D At = FVector2D::ZeroVector, Look = FVector2D(0.0, 1.0); // in the room, cm
	TArray<FVector2D> Way;	// corners still to pass, the last one first
	float Wait = 0.f, Walked = 0.f;
	enum class EDoes : uint8 { Looks, Queues, Leaves, Away } Does = EDoes::Looks;
	int32 Left = 2;	  // shelves still to see before the till
	int32 Place = -1; // in the queue they walk or stand at
	int32 Dress = 0, Clothes = 0; // who they are (City/WalkingBody)
};

// a customer on the way out, for City/CityPeople
struct FShopLeaver
{
	int32 Shop = -1, Look = 0, Clothes = 0;
	FVector At = FVector::ZeroVector;
};

struct FShopRoom
{
	FString Name, Sells;
	FVector Corner;			// left end of the room seen from the street, on the face of the wall (cm)
	FVector Right, In;		// unit vectors: along the wall, into the room
	FVector2D Size;			// cm
	FVector Till;			// where F buys something
	TArray<TPair<FVector, FVector>> Keepers; // where they stand and where they look
	TArray<FVector> Lamps;
	TArray<TPair<FVector, FVector>> Seats; // floor under the chair, way to the table
	TArray<FBox2D> Shelves; // of the things below, those with goods
	TArray<FBox2D> Things; // furniture in the way, x along the wall and y into the room
	FTransform Shutter;
	FVector Door;		// middle of the entrance
	bool bBig = false;	// a supermarket
	bool bService = false; // hospital, police: always open, nobody browses
	FVector Wake;		// where the player finds themself in there
	bool bOpen = true;
};

UCLASS()
class AShopInteriors : public AActor
{
	GENERATED_BODY()

public:
	AShopInteriors();

	virtual void Tick(float DeltaSeconds) override;

	// F at a shelf: into the basket; at the till: pays for it, or buys what the shop sells. False: neither is here
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	bool Press();

	// for the HUD, in the language of the player; empty: nothing
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	FString GetWords(bool bItalian) const;

	// a passer-by goes in. Taken: they are a customer now; Unseen: nobody looks inside that shop; Full: no room for them
	enum class EWelcome : uint8 { Taken, Unseen, Full };
	EWelcome Welcome(int32 Shop, int32 Look, int32 Clothes);
	bool TakeLeaver(FShopLeaver& Out); // false: nobody has just gone out
	bool IsBrowsed(int32 Shop) const { return Rooms.IsValidIndex(Shop) && !Rooms[Shop].bService; } // one goes in to buy

	// for the tests
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	int32 GetBasket() const { return Owed; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	FVector GetShelf(int32 Shop, int32 Index, FVector& Way) const;

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	int32 GetNumShops() const { return Rooms.Num(); }

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	FString GetShop(int32 Index, FVector& Door, FVector& Till, FVector& In) const;

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	bool IsShopOpen(int32 Index) const { return Rooms.IsValidIndex(Index) && Rooms[Index].bOpen; }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	int32 CountOpen() const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	int32 CountQueue(int32& BeforePlayer) const { BeforePlayer = Ahead; return Queue.Num(); }
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	TArray<FVector> GetShoppers() const;

	// the nearest emergency room ("care") or police station ("police"): its name, where one comes to and which way one looks; empty: none
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Shops")
	FString FindService(const FString& Kind, FVector Near, FVector& At, FVector& Way) const;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Shops")
	FString ShopFile = CityFiles::Shops;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Shops")
	float DrawDistance = 6000.f; // cm

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Shops")
	float Brightness = 14.f; // candelas of one lamp

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 NumKeepers = 6, NumGuests = 10, NumShoppers = 8, NumLights = 10;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Stands;

	UPROPERTY()
	TArray<FWalkingBody> People;

	UPROPERTY()
	TArray<TObjectPtr<UPointLightComponent>> Lights;

	UPROPERTY()
	TObjectPtr<ADeliverySystem> Purse;

	UPROPERTY()
	TObjectPtr<ACityWeather> Weather;

	UPROPERTY()
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Shutters;

	// customers at the tables: which seats are taken depends on day, hour and shop only
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Chairs;

	UPROPERTY()
	TArray<FWalkingBody> Guests;

	void Seat(const FVector& Eye);

	// customers on their feet, in the open shop nearest to the player
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Feet;

	UPROPERTY()
	TArray<FWalkingBody> Browsing;

	TArray<FShopper> Shoppers;
	TArray<FShopLeaver> Leavers;
	int32 Busy = INDEX_NONE, Inside = 0; // that shop, how many are in it
	FIntPoint Cells = FIntPoint(0, 0);
	TArray<uint8> Open;		 // of the floor of that shop, cell by cell: one can stand there and get there from the door
	TArray<int32> Goals;	 // cells beside the furniture
	void Browse(const FVector& Eye);
	void Survey(const FShopRoom& Room);
	bool Clear(const FVector2D& A, const FVector2D& B) const;
	void Send(FShopper& One);
	bool GoTo(FShopper& One, int32 Goal);

	// the queue at the till: where one stands, first who pays; and who is in it
	TArray<FVector2D> Spots;
	TArray<int32> Queue;
	int32 Entrance = INDEX_NONE; // cell
	int32 Ahead = 0;			 // people who were there before the player
	float Paying = 0.f;
	void LineUp(const FShopRoom& Room);
	void Serve(float DeltaSeconds);
	void Walk(float DeltaSeconds);

	int32 Shut = INDEX_NONE; // closed shop whose door is in front of the player
	void OpenAndClose(const FVector& Eye);

	TArray<FShopRoom> Rooms;
	TArray<FString> PieceNames;
	int32 Here = INDEX_NONE, Last = INDEX_NONE; // room whose till is within reach; room of the last purchase
	float NextLook = 0.f, SayTime = 0.f, Clock = 0.f;
	bool bPoor = false;

	// the basket
	int32 Around = INDEX_NONE, Ware = INDEX_NONE; // shop the player is in, goods of the shelf in front
	int32 BasketOf = INDEX_NONE, Owed = 0, NumTaken = 0; // euros, pieces
	float Food = 0.f;
	enum class ESay : uint8 { Bought, Paid, Back, Settled } Say = ESay::Bought;
	void LookAtShelves(const APawn* Pawn);

	void Place(const FVector& Eye);
};
