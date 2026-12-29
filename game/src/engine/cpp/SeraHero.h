// SeraHero.h — мобильный персонаж «Сера Бездны» (UE 5.4, C++)
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "SeraHero.generated.h"

class UAbilitySystemComponent;
class UInputAction;
class UDataTable;

UENUM(BlueprintType)
enum class ECombatStyle : uint8 { Sword UMETA(DisplayName="Меч"),
                                  Axe   UMETA(DisplayName="Секира"),
                                  Magic UMETA(DisplayName="Магия") };

UCLASS()
class SERA_API ASeraHero : public ACharacter, public IAbilitySystemInterface
{
    GENERATED_BODY()
public:
    ASeraHero();

    virtual void BeginPlay() override;
    virtual void SetupPlayerInputComponent(UInputComponent* In) override;
    virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override { return ASC; }

    UPROPERTY(EditAnywhere, Category="Combat") ECombatStyle CurrentStyle = ECombatStyle::Sword;
    UPROPERTY(EditAnywhere, Category="Combat") float DodgeCostStamina = 20.f;
    UPROPERTY(EditAnywhere, Category="Mobile") float TouchAttackRadius = 180.f; // авто-захват цели под пальцем

    UFUNCTION(BlueprintCallable, Category="Story") void OnQuestCompleted(FName QuestID); // выдаёт очки навыков
    UFUNCTION(BlueprintCallable, Category="Skins")  void EquipSkin(FName Category, FName SkinRowID);

protected:
    UPROPERTY(VisibleAnywhere) TObjectPtr<UAbilitySystemComponent> ASC;
    UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> CameraBoom;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> FollowCam;
    UPROPERTY(EditDefaultsOnly) TObjectPtr<UDataTable> DT_SkillTrees; // JSON из game_config.py
    UPROPERTY(EditDefaultsOnly) TObjectPtr<UDataTable> DT_Skins;

    UPROPERTY(EditDefaultsOnly) TObjectPtr<UInputAction> IA_Move;   // виртуальный стик
    UPROPERTY(EditDefaultsOnly) TObjectPtr<UInputAction> IA_Attack; // кнопка справа
    UPROPERTY(EditDefaultsOnly) TObjectPtr<UInputAction> IA_Dodge;
    UPROPERTY(EditDefaultsOnly) TObjectPtr<UInputAction> IA_Sign1;  // свайп-колесо знаков

    void DoAttack();
    void DoDodge();
    void CastSign(int32 SignIndex);
};
