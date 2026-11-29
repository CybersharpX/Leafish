#include "leafish_client.hpp"

#include <cmath>
#include <optional>
#include <stdexcept>

#include "botcraft/Game/AssetsManager.hpp"
#include "botcraft/Game/Entities/EntityManager.hpp"
#include "botcraft/Game/Entities/LocalPlayer.hpp"
#include "botcraft/Game/Entities/entities/Entity.hpp"
#include "botcraft/Game/Inventory/InventoryManager.hpp"
#include "botcraft/Game/Inventory/Item.hpp"
#include "botcraft/Game/Inventory/Window.hpp"
#include "botcraft/Game/World/Blockstate.hpp"
#include "botcraft/Game/World/World.hpp"
#include "botcraft/Network/NetworkManager.hpp"
#include "botcraft/Utilities/Logger.hpp"

#include "botcraft/AI/Tasks/AllTasks.hpp"

#include "protocolCraft/Packets/Game/Clientbound/ClientboundAddEntityPacket.hpp"
#if PROTOCOL_VERSION < 764 /* < 1.20.2 */
#include "protocolCraft/Packets/Game/Clientbound/ClientboundAddPlayerPacket.hpp"
#endif
#include "protocolCraft/Packets/Game/Clientbound/ClientboundBlockUpdatePacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundContainerClosePacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundContainerSetContentPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundContainerSetSlotPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundDisconnectPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundLevelChunkWithLightPacket.hpp"
#if PROTOCOL_VERSION <= 757 /* <= 1.18 */
#include "protocolCraft/Packets/Game/Clientbound/ClientboundLevelChunkPacket.hpp"
#endif
#include "protocolCraft/Packets/Game/Clientbound/ClientboundLoginPacket.hpp"
#if PROTOCOL_VERSION < 769 /* < 1.21.4 */
#include "protocolCraft/Packets/Game/Clientbound/ClientboundRemoveEntityPacket.hpp"
#endif
#include "protocolCraft/Packets/Game/Clientbound/ClientboundRemoveEntitiesPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundRespawnPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundSectionBlocksUpdatePacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundSetHealthPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundPlayerPositionPacket.hpp"
#if PROTOCOL_VERSION < 761 /* < 1.19.3 */
#include "protocolCraft/Packets/Game/Clientbound/ClientboundPlayerInfoPacket.hpp"
#else
#include "protocolCraft/Packets/Game/Clientbound/ClientboundPlayerInfoUpdatePacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundPlayerInfoRemovePacket.hpp"
#endif
#include "protocolCraft/Packets/Game/Clientbound/ClientboundOpenScreenPacket.hpp"
#include "protocolCraft/Types/Chat/Chat.hpp"
#if PROTOCOL_VERSION > 758 /* > 1.18.2 */
#include "protocolCraft/Packets/Game/Clientbound/ClientboundDisguisedChatPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundPlayerChatPacket.hpp"
#include "protocolCraft/Packets/Game/Clientbound/ClientboundSystemChatPacket.hpp"
#endif
#include "protocolCraft/Packets/Configuration/Clientbound/ClientboundDisconnectPacket.hpp"
#include "protocolCraft/Packets/Login/Clientbound/ClientboundLoginDisconnectPacket.hpp"

#include "protocolCraft/Packets/Game/Serverbound/ServerboundAttackPacket.hpp"
#include "protocolCraft/Packets/Game/Serverbound/ServerboundInteractPacket.hpp"
#include "protocolCraft/Packets/Game/Serverbound/ServerboundSwingPacket.hpp"
#include "protocolCraft/Packets/Game/Serverbound/ServerboundUseItemPacket.hpp"

namespace leafish
{
    LeafishClient::LeafishClient()
        : Botcraft::SimpleBehaviourClient()
    {
    }

    LeafishClient::~LeafishClient()
    {
        try
        {
            Disconnect();
        }
        catch (...)
        {
        }
    }

    // ------------------------------------------------------------------
    // Connection
    // ------------------------------------------------------------------

    void LeafishClient::Connect(const std::string& address, const std::string& username)
    {
        if (username.empty())
        {
            ConnectMicrosoft(address);
            return;
        }
        // ConnectionClient::Connect handles offline mode when login is non-empty.
        Botcraft::ConnectionClient::Connect(address, username);
        PushEvent("connect");
    }

    void LeafishClient::ConnectMicrosoft(const std::string& address, const std::string& cache_key)
    {
        Botcraft::ConnectionClient::ConnectMicrosoft(address, cache_key);
        PushEvent("connect");
    }

    void LeafishClient::ConnectMinecraftToken(const std::string& address, const std::string& minecraft_token)
    {
        Botcraft::ConnectionClient::ConnectMinecraftToken(address, minecraft_token);
        PushEvent("connect");
    }

    void LeafishClient::Disconnect()
    {
        Botcraft::SimpleBehaviourClient::Disconnect();
        {
            std::lock_guard<std::mutex> lock(event_mutex);
            event_queue.clear();
        }
    }

    bool LeafishClient::IsConnected() const
    {
        auto nm = GetNetworkManager();
        return nm != nullptr && !GetShouldBeClosed()
            && nm->GetConnectionState() == ProtocolCraft::ConnectionState::Play;
    }

    std::string LeafishClient::GetUsername() const
    {
        auto nm = GetNetworkManager();
        return nm ? nm->GetMyName() : std::string();
    }

    std::string LeafishClient::GetConnectionStateName() const
    {
        auto nm = GetNetworkManager();
        if (!nm)
        {
            return "none";
        }
        switch (nm->GetConnectionState())
        {
            case ProtocolCraft::ConnectionState::None: return "none";
            case ProtocolCraft::ConnectionState::Handshake: return "handshake";
            case ProtocolCraft::ConnectionState::Status: return "status";
            case ProtocolCraft::ConnectionState::Login: return "login";
            case ProtocolCraft::ConnectionState::Play: return "play";
#if PROTOCOL_VERSION > 763 /* > 1.20.1 */
            case ProtocolCraft::ConnectionState::Configuration: return "configuration";
#endif
            default: return "unknown";
        }
    }

    // ------------------------------------------------------------------
    // Events
    // ------------------------------------------------------------------

    void LeafishClient::PushEvent(const std::string& name, std::vector<EventArg> args)
    {
        std::lock_guard<std::mutex> lock(event_mutex);
        // Bound the queue: drop oldest events if Python is not draining fast
        // enough. A full queue means the consumer is stuck; better to lose
        // events than grow memory without limit.
        constexpr size_t max_queue_size = 10000;
        while (event_queue.size() >= max_queue_size)
        {
            event_queue.pop_front();
        }
        event_queue.push_back({ name, std::move(args) });
    }

    std::vector<LeafishEvent> LeafishClient::PopEvents(const size_t max_events)
    {
        std::lock_guard<std::mutex> lock(event_mutex);
        std::vector<LeafishEvent> out;
        while (!event_queue.empty() && out.size() < max_events)
        {
            out.push_back(std::move(event_queue.front()));
            event_queue.pop_front();
        }
        return out;
    }

    namespace
    {
        std::string UuidToString(const ProtocolCraft::UUID& uuid)
        {
            static const char* hex = "0123456789abcdef";
            std::string out;
            out.reserve(36);
            for (size_t i = 0; i < uuid.size(); ++i)
            {
                if (i == 4 || i == 6 || i == 8 || i == 10)
                {
                    out.push_back('-');
                }
                out.push_back(hex[uuid[i] >> 4]);
                out.push_back(hex[uuid[i] & 0xF]);
            }
            return out;
        }
    }

    void LeafishClient::UpdateKnownPlayers()
    {
        // Diff the tab-list name map maintained by ManagersClient and emit
        // player_join / player_leave events.
        auto players = GetOnlinePlayers();
        std::unordered_map<std::string, std::string> current;
        for (const auto& p : *players)
        {
            current[UuidToString(p.first)] = p.second;
        }

        for (const auto& [uuid, name] : current)
        {
            if (known_players.find(uuid) == known_players.end())
            {
                PushEvent("player_join", { name });
            }
        }
        for (const auto& [uuid, name] : known_players)
        {
            if (current.find(uuid) == current.end())
            {
                PushEvent("player_leave", { name });
            }
        }
        known_players = std::move(current);
    }

    std::string LeafishClient::ChatToString(const ProtocolCraft::Chat& chat)
    {
#if PROTOCOL_VERSION < 765 /* < 1.20.3 */
        return chat.GetRawText().empty() ? chat.GetText() : chat.GetRawText();
#else
        return chat.GetText();
#endif
    }

    // ------------------------------------------------------------------
    // Packet handlers -> events
    // ------------------------------------------------------------------

    void LeafishClient::Handle(ProtocolCraft::ClientboundLoginPacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundPlayerPositionPacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);

        double x = 0.0, y = 0.0, z = 0.0, yaw = 0.0, pitch = 0.0;
#if PROTOCOL_VERSION > 767 /* > 1.21.1 */
        const auto& change = packet.GetChange();
        const auto& pos = change.GetPosition();
        x = pos[0];
        y = pos[1];
        z = pos[2];
        yaw = change.GetYRot();
        pitch = change.GetXRot();
#else
        x = packet.GetX();
        y = packet.GetY();
        z = packet.GetZ();
        yaw = packet.GetYRot();
        pitch = packet.GetXRot();
#endif

        if (!spawn_emitted)
        {
            spawn_emitted = true;
            PushEvent("spawn", { x, y, z });
        }
        else
        {
            PushEvent("position_change", { x, y, z, yaw, pitch });
        }
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundRespawnPacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);
        PushEvent("respawn");
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundSetHealthPacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);
        const float health = packet.GetHealth();
        const int food = packet.GetFood();
        if (last_health > 0.0f && health <= 0.0f)
        {
            PushEvent("death", { static_cast<double>(health) });
        }
        last_health = health;
        PushEvent("health_change", { static_cast<double>(health), static_cast<long long>(food) });
    }

#if PROTOCOL_VERSION > 758 /* > 1.18.2 */
    void LeafishClient::Handle(ProtocolCraft::ClientboundSystemChatPacket& packet)
    {
        PushEvent("system_chat", { ChatToString(packet.GetContent()) });
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundPlayerChatPacket& packet)
    {
#if PROTOCOL_VERSION >= 761 /* >= 1.19.3 */
        const std::string username = GetPlayerName(packet.GetSender());
        const std::string message = packet.GetBody().GetContent();
#else
        const std::string username;
        const std::string message;
#endif
        PushEvent("chat", { username, message });
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundDisguisedChatPacket& packet)
    {
        PushEvent("disguised_chat", { ChatToString(packet.GetMessage()) });
    }
#endif

    void LeafishClient::Handle(ProtocolCraft::ClientboundDisconnectPacket& packet)
    {
        PushEvent("disconnect", { ChatToString(packet.GetReason()) });
        Botcraft::ConnectionClient::Handle(packet);
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundLoginDisconnectPacket& packet)
    {
#if PROTOCOL_VERSION < 765 /* < 1.20.3 */
        PushEvent("disconnect", { ChatToString(packet.GetReason()) });
#else
        PushEvent("disconnect", { packet.GetReason() });
#endif
        Botcraft::ConnectionClient::Handle(packet);
    }

#if PROTOCOL_VERSION > 763 /* > 1.20.1 */
    void LeafishClient::Handle(ProtocolCraft::ClientboundDisconnectConfigurationPacket& packet)
    {
        PushEvent("disconnect", { ChatToString(packet.GetReason()) });
        Botcraft::ConnectionClient::Handle(packet);
    }
#endif

    void LeafishClient::Handle(ProtocolCraft::ClientboundBlockUpdatePacket& packet)
    {
        const auto& pos = packet.GetPos();
        PushEvent("block_update",
            { static_cast<long long>(pos.GetX()), static_cast<long long>(pos.GetY()), static_cast<long long>(pos.GetZ()),
              static_cast<long long>(packet.GetBlockstate()) });
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundSectionBlocksUpdatePacket& packet)
    {
        // Per-block positions inside section updates are packed; emit an
        // aggregate event and let consumers re-query the world if needed.
#if PROTOCOL_VERSION < 739 /* < 1.16.2 */
        PushEvent("blocks_update",
            { static_cast<long long>(packet.GetChunkX()), static_cast<long long>(packet.GetChunkZ()),
              static_cast<long long>(packet.GetRecords().size()) });
#else
        const long long section_pos = packet.GetSectionPos();
        // Same decoding as Botcraft::World: chunk coords of the section origin.
        const long long chunk_x = 16LL * (section_pos >> 42);
        const long long chunk_z = 16LL * ((section_pos << 22) >> 42);
        PushEvent("blocks_update",
            { chunk_x, chunk_z, static_cast<long long>(packet.GetPosState().size()) });
#endif
    }

#if PROTOCOL_VERSION > 757 /* > 1.18 */
    void LeafishClient::Handle(ProtocolCraft::ClientboundLevelChunkWithLightPacket& packet)
    {
        PushEvent("chunk_loaded",
            { static_cast<long long>(packet.GetX()), static_cast<long long>(packet.GetZ()) });
    }
#else
    void LeafishClient::Handle(ProtocolCraft::ClientboundLevelChunkPacket& packet)
    {
        PushEvent("chunk_loaded",
            { static_cast<long long>(packet.GetX()), static_cast<long long>(packet.GetZ()) });
    }
#endif

    void LeafishClient::Handle(ProtocolCraft::ClientboundAddEntityPacket& packet)
    {
        PushEvent("entity_spawn",
            { static_cast<long long>(packet.GetEntityId()), static_cast<long long>(packet.GetType()) });
    }

#if PROTOCOL_VERSION < 764 /* < 1.20.2 */
    void LeafishClient::Handle(ProtocolCraft::ClientboundAddPlayerPacket& packet)
    {
        PushEvent("entity_spawn",
            { static_cast<long long>(packet.GetEntityId()), -1LL });
    }
#endif

    void LeafishClient::Handle(ProtocolCraft::ClientboundRemoveEntitiesPacket& packet)
    {
        for (const auto& id : packet.GetEntityIds())
        {
            PushEvent("entity_despawn", { static_cast<long long>(id) });
        }
    }

#if PROTOCOL_VERSION < 769 /* < 1.21.4 */
    void LeafishClient::Handle(ProtocolCraft::ClientboundRemoveEntityPacket& packet)
    {
        PushEvent("entity_despawn", { static_cast<long long>(packet.GetEntityId()) });
    }
#endif

#if PROTOCOL_VERSION < 761 /* < 1.19.3 */
    void LeafishClient::Handle(ProtocolCraft::ClientboundPlayerInfoPacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);
        UpdateKnownPlayers();
    }
#else
    void LeafishClient::Handle(ProtocolCraft::ClientboundPlayerInfoUpdatePacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);
        UpdateKnownPlayers();
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundPlayerInfoRemovePacket& packet)
    {
        Botcraft::ManagersClient::Handle(packet);
        UpdateKnownPlayers();
    }
#endif

    void LeafishClient::Handle(ProtocolCraft::ClientboundContainerSetContentPacket& packet)
    {
        PushEvent("inventory_update",
            { static_cast<long long>(packet.GetContainerId()), static_cast<long long>(packet.GetItems().size()) });
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundContainerSetSlotPacket& packet)
    {
        PushEvent("inventory_update",
            { static_cast<long long>(packet.GetContainerId()), static_cast<long long>(packet.GetSlot()) });
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundOpenScreenPacket& packet)
    {
        PushEvent("container_open");
    }

    void LeafishClient::Handle(ProtocolCraft::ClientboundContainerClosePacket& packet)
    {
        PushEvent("container_close");
    }

    // ------------------------------------------------------------------
    // Actions (blocking; call from a worker thread)
    // ------------------------------------------------------------------

    bool LeafishClient::Say(const std::string& message)
    {
        return SyncAction(10000, Botcraft::Say, message) == Botcraft::Status::Success;
    }

    bool LeafishClient::SendCommand(const std::string& command)
    {
        return SyncAction(10000, Botcraft::Say, "/" + command) == Botcraft::Status::Success;
    }

    bool LeafishClient::Dig(const int x, const int y, const int z, const int timeout_ms)
    {
        return SyncAction(timeout_ms, Botcraft::Dig,
            Botcraft::Position(x, y, z), true, Botcraft::PlayerDiggingFace::Up, true)
            == Botcraft::Status::Success;
    }

    bool LeafishClient::PlaceBlock(const std::string& item_name, const int x, const int y, const int z,
        const int timeout_ms, const bool wait_confirmation)
    {
        return SyncAction(timeout_ms, Botcraft::PlaceBlock,
            item_name, Botcraft::Position(x, y, z), std::nullopt, wait_confirmation, false, true)
            == Botcraft::Status::Success;
    }

    bool LeafishClient::GoTo(const int x, const int y, const int z,
        const int dist_tolerance, const int timeout_ms, const bool allow_jump, const bool sprint)
    {
        return SyncAction(timeout_ms, Botcraft::GoTo,
            Botcraft::Position(x, y, z), dist_tolerance, 0, 0, allow_jump, sprint, 1.0f)
            == Botcraft::Status::Success;
    }

    bool LeafishClient::LookAt(const double x, const double y, const double z)
    {
        return SyncAction(5000, Botcraft::LookAt,
            Botcraft::Vector3<double>(x, y, z), true, true) == Botcraft::Status::Success;
    }

    bool LeafishClient::InteractEntity(const int entity_id)
    {
        return SyncAction(15000, Botcraft::InteractEntity,
            entity_id, Botcraft::Hand::Main, true) == Botcraft::Status::Success;
    }

    bool LeafishClient::AttackEntity(const int entity_id)
    {
        auto entity_manager = GetEntityManager();
        auto entity = entity_manager ? entity_manager->GetEntity(entity_id) : nullptr;
        auto player = entity_manager ? entity_manager->GetLocalPlayer() : nullptr;
        if (!entity || !player)
        {
            return false;
        }

        // Face the entity first so the hit registers server-side.
        const Botcraft::Vector3<double> target =
            entity->GetPosition() + Botcraft::Vector3<double>(0.0, entity->GetHeight() / 2.0, 0.0);
        player->LookAt(target, true);

        auto nm = GetNetworkManager();
        if (!nm)
        {
            return false;
        }

#if PROTOCOL_VERSION > 774 /* > 1.21.11 */
        auto attack = std::make_shared<ProtocolCraft::ServerboundAttackPacket>();
        attack->SetEntityId(entity_id);
        nm->Send(attack);
#else
        auto interact = std::make_shared<ProtocolCraft::ServerboundInteractPacket>();
        interact->SetEntityId(entity_id);
        interact->SetAction(1); // attack
#if PROTOCOL_VERSION > 722 /* > 1.15.2 */
        interact->SetUsingSecondaryAction(false);
#endif
        nm->Send(interact);
#endif
#if PROTOCOL_VERSION < 777 /* < 26.3 */
        auto swing = std::make_shared<ProtocolCraft::ServerboundSwingPacket>();
        swing->SetHand(static_cast<int>(Botcraft::Hand::Main));
        nm->Send(swing);
#endif
        return true;
    }

    bool LeafishClient::InteractBlock(const int x, const int y, const int z, const int face)
    {
        return SyncAction(10000, Botcraft::InteractWithBlock,
            Botcraft::Position(x, y, z),
            static_cast<Botcraft::PlayerDiggingFace>(face), true) == Botcraft::Status::Success;
    }

    bool LeafishClient::EquipItem(const std::string& item_name)
    {
        return SyncAction(15000, Botcraft::SetItemInHand,
            item_name, Botcraft::Hand::Main) == Botcraft::Status::Success;
    }

    bool LeafishClient::SelectHotbarSlot(const int index)
    {
        return SyncAction(5000, Botcraft::SelectHotbarSlot, index)
            == Botcraft::Status::Success;
    }

    bool LeafishClient::Respawn()
    {
        Botcraft::ConnectionClient::Respawn();
        return true;
    }

    // ------------------------------------------------------------------
    // Movement inputs
    // ------------------------------------------------------------------

    namespace
    {
        Botcraft::LocalPlayer* GetPlayerOrNull(leafish::LeafishClient& client)
        {
            auto em = client.GetEntityManager();
            return em ? em->GetLocalPlayer().get() : nullptr;
        }
    }

    void LeafishClient::SetInputForward(const float value)
    {
        if (auto* p = GetPlayerOrNull(*this)) { p->SetInputsForward(value); }
    }

    void LeafishClient::SetInputLeft(const float value)
    {
        if (auto* p = GetPlayerOrNull(*this)) { p->SetInputsLeft(value); }
    }

    void LeafishClient::SetInputJump(const bool value)
    {
        if (auto* p = GetPlayerOrNull(*this)) { p->SetInputsJump(value); }
    }

    void LeafishClient::SetInputSneak(const bool value)
    {
        if (auto* p = GetPlayerOrNull(*this)) { p->SetInputsSneak(value); }
    }

    void LeafishClient::SetInputSprint(const bool value)
    {
        if (auto* p = GetPlayerOrNull(*this)) { p->SetInputsSprint(value); }
    }

    // ------------------------------------------------------------------
    // State
    // ------------------------------------------------------------------

    bool LeafishClient::HasSpawned() const
    {
        return spawn_emitted;
    }

    std::vector<double> LeafishClient::GetPosition() const
    {
        auto player = GetLocalPlayer();
        if (!player)
        {
            return {};
        }
        const auto p = player->GetPosition();
        return { p.x, p.y, p.z };
    }

    std::vector<double> LeafishClient::GetRotation() const
    {
        auto player = GetLocalPlayer();
        if (!player)
        {
            return {};
        }
        return { static_cast<double>(player->GetYaw()), static_cast<double>(player->GetPitch()) };
    }

    double LeafishClient::GetHealth() const
    {
        auto player = GetLocalPlayer();
        return player ? static_cast<double>(player->GetHealth()) : 0.0;
    }

    int LeafishClient::GetFood() const
    {
        auto player = GetLocalPlayer();
        return player ? player->GetFood() : 0;
    }

    std::string LeafishClient::GetGameModeName() const
    {
        auto player = GetLocalPlayer();
        if (!player)
        {
            return "unknown";
        }
        switch (player->GetGameMode())
        {
            case Botcraft::GameType::Survival: return "survival";
            case Botcraft::GameType::Creative: return "creative";
            case Botcraft::GameType::Adventure: return "adventure";
            case Botcraft::GameType::Spectator: return "spectator";
            default: return "unknown";
        }
    }

    std::string LeafishClient::GetDimension() const
    {
        auto world = GetWorld();
        if (!world)
        {
            return "";
        }
#if PROTOCOL_VERSION < 719 /* < 1.16 */
        return std::to_string(static_cast<int>(world->GetCurrentDimension()));
#else
        return world->GetCurrentDimension();
#endif
    }

    int LeafishClient::GetDayTime() const
    {
        return Botcraft::ManagersClient::GetDayTime();
    }

    // ------------------------------------------------------------------
    // World
    // ------------------------------------------------------------------

    std::vector<std::string> LeafishClient::GetBlockName(const int x, const int y, const int z) const
    {
        auto world = GetWorld();
        if (!world)
        {
            return {};
        }
        const Botcraft::Position pos(x, y, z);
        const Botcraft::Blockstate* bs = world->GetBlock(pos);
        if (!bs)
        {
            return {};
        }
        return { bs->GetName(), std::to_string(bs->GetId()) };
    }

    bool LeafishClient::IsBlockLoaded(const int x, const int y, const int z) const
    {
        auto world = GetWorld();
        return world && world->IsLoaded(Botcraft::Position(x, y, z));
    }

    std::vector<EntitySnapshot> LeafishClient::GetEntities() const
    {
        std::vector<EntitySnapshot> out;
        auto em = GetEntityManager();
        if (!em)
        {
            return out;
        }
        auto entities = em->GetEntities();
        for (const auto& [id, entity] : *entities)
        {
            if (!entity)
            {
                continue;
            }
            const auto p = entity->GetPosition();
            out.push_back(EntitySnapshot{
                entity->GetEntityID(),
                p.x, p.y, p.z,
                entity->GetName(),
                entity->IsLocalPlayer()
            });
        }
        return out;
    }

    std::vector<std::pair<std::string, std::string>> LeafishClient::GetOnlinePlayerList() const
    {
        std::vector<std::pair<std::string, std::string>> out;
        auto players = GetOnlinePlayers();
        for (const auto& p : *players)
        {
            out.emplace_back(UuidToString(p.first), p.second);
        }
        return out;
    }

    // ------------------------------------------------------------------
    // Inventory
    // ------------------------------------------------------------------

    std::vector<std::vector<std::string>> LeafishClient::GetInventoryItems() const
    {
        std::vector<std::vector<std::string>> out;
        auto im = GetInventoryManager();
        if (!im)
        {
            return out;
        }
        auto inv = im->GetPlayerInventory();
        if (!inv)
        {
            return out;
        }
        auto& assets = Botcraft::AssetsManager::getInstance();
        const auto slots = inv->GetSlots();
        for (const auto& [index, slot] : slots)
        {
            if (slot.IsEmptySlot())
            {
                continue;
            }
            const int item_id = slot.GetItemId();
            std::string name = "unknown";
            if (const Botcraft::Item* item = assets.GetItem(static_cast<Botcraft::ItemId>(item_id)))
            {
                name = item->GetName();
            }
            out.push_back({
                std::to_string(index),
                name,
                std::to_string(slot.GetItemCount()),
                std::to_string(item_id)
            });
        }
        return out;
    }

    int LeafishClient::GetSelectedHotbarSlot() const
    {
        auto im = GetInventoryManager();
        return im ? static_cast<int>(im->GetIndexHotbarSelected()) : 0;
    }
} // namespace leafish
