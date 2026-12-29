// SeraHero.cpp — GAS-навыки, мобильный ввод, скины
#include "SeraHero.h"
#include "AbilitySystemComponent.h"
#include "EnhancedInputComponent.h"
#include "Kismet/GameplayStatics.h"

ASeraHero::ASeraHero()
{
    PrimaryActorTick.bCanEverTick = false; // событийная модель — экономия батареи

    ASC = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("ASC"));

    CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
    CameraBoom->SetupAttachment(RootComponent);
    CameraBoom->TargetArmLength = 420.f;      // third-person как в Ведьмаке
    CameraBoom->bUsePawnControlRotation = true;

    FollowCam = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCam"));
    FollowCam->SetupAttachment(CameraBoom);
    // Мобильная камера: фикс. FOV 75, без motion blur (батарея/60 FPS)
}

void ASeraHero::BeginPlay()
{
    Super::BeginPlay();
    // Подписка на геймплей-теги навыков из DT_SkillTrees (экспорт scripts/export_datatables.py)
}

void ASeraHero::SetupPlayerInputComponent(UInputComponent* In)
{
    Super::SetupPlayerInputComponent(In);
    if (auto* EIC = Cast<UEnhancedInputComponent>(In))
    {
        EIC->BindAction(IA_Attack, ETriggerEvent::Started, this, &ASeraHero::DoAttack);
        EIC->BindAction(IA_Dodge,  ETriggerEvent::Started, this, &ASeraHero::DoDodge);
    }
}

void ASeraHero::DoAttack()
{
    // Авто-прицел под тач: ближайший враг в радиусе TouchAttackRadius
    const FGameplayTag Activation =
        CurrentStyle == ECombatStyle::Sword
            ? FGameplayTag::RequestGameplayTag(FName("Ability.Melee.Sword"))
            : CurrentStyle == ECombatStyle::Axe
                ? FGameplayTag::RequestGameplayTag(FName("Ability.Melee.Axe"))
                : FGameplayTag::RequestGameplayTag(FName("Ability.Magic.Sign"));
    ASC->TryActivateAbilitiesByTag(FGameplayTagContainer(Activation));
}

void ASeraHero::DoDodge()
{
    // Montage_Roll + i-frames 0.3s, стамина -= DodgeCostStamina
}

void ASeraHero::CastSign(int32 SignIndex)
{
    // Niagara-знак (аналоги Igni/Aard/Quen): индекс -> Tag Ability.Magic.Sign.N
}

void ASeraHero::OnQuestCompleted(FName QuestID)
{
    // Контракт совпадает с progression.py::complete_quest():
    // +3 очка навыков за квест, +5 за боссов, разблокировка ветки SKILL_TREES.
    // ASC->SetLooseGameplayTagCount(Tag_StorySkillPoints, Delta);
}

void ASeraHero::EquipSkin(FName Category, FName SkinRowID)
{
    if (!DT_Skins) return;
    // Строка DT_Skins: { Mesh | MaterialOverride | NiagaraEffect }.
    // Скины даёт боевой пропуск (IAP) и лавка за 'Осколки' — только косметика.
}
