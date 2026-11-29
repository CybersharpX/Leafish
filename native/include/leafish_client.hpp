#pragma once

#include <cstddef>
#include <deque>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <variant>
#include <vector>

#include "botcraft/AI/SimpleBehaviourClient.hpp"
#include "botcraft/Game/Vector3.hpp"

namespace leafish
{
    /// Variant type used for event arguments crossing the C++/Python boundary.
    /// Conversion to Python objects happens in bindings.cpp under the GIL.
    using EventArg = std::variant<std::string, double, long long, int, bool>;

    struct LeafishEvent
    {
        std::string name;
        std::vector<EventArg> args;
    };

    struct EntitySnapshot
    {
        int id = 0;
        double x = 0.0;
        double y = 0.0;
        double z = 0.0;
        std::string name;
        bool is_local_player = false;
    };

    /// LeafishClient is a Botcraft::SimpleBehaviourClient that additionally:
    ///  - translates interesting protocol packets into a thread-safe event queue
    ///    drained by the Python asyncio layer
    ///  - exposes synchronous wrappers around Botcraft behaviour-tree tasks
    ///    (dig, place, goto, look_at, ...) which block until completion and
    ///    must be called from a worker thread, never the asyncio loop
    class LeafishClient : public Botcraft::SimpleBehaviourClient
    {
    public:
        LeafishClient();
        ~LeafishClient() override;

        // ---------------- Connection ----------------

        /// Offline-mode connect (username != "") or Microsoft auth flow ("").
        /// Blocks until the login sequence completes or fails.
        void Connect(const std::string& address, const std::string& username);
        void ConnectMicrosoft(const std::string& address, const std::string& cache_key = "");
        void ConnectMinecraftToken(const std::string& address, const std::string& minecraft_token);
        void Disconnect() override;

        bool IsConnected() const;
        std::string GetUsername() const;
        std::string GetConnectionStateName() const;

        // ---------------- Events ----------------

        /// Drain up to max_events pending events. Thread-safe.
        std::vector<LeafishEvent> PopEvents(const size_t max_events = 512);

        // ---------------- Actions ----------------
        // All of these block until the underlying behaviour-tree task
        // completes or times out. They must be invoked off the asyncio
        // event loop (e.g. via asyncio.to_thread / run_in_executor).
        // Only one action may run at a time per client.

        bool Say(const std::string& message);
        bool SendCommand(const std::string& command);
        bool Dig(const int x, const int y, const int z, const int timeout_ms = 10000);
        bool PlaceBlock(const std::string& item_name, const int x, const int y, const int z,
            const int timeout_ms = 10000, const bool wait_confirmation = true);
        bool GoTo(const int x, const int y, const int z,
            const int dist_tolerance = 1, const int timeout_ms = 30000,
            const bool allow_jump = true, const bool sprint = true);
        bool LookAt(const double x, const double y, const double z);
        bool InteractEntity(const int entity_id);
        bool AttackEntity(const int entity_id);
        bool InteractBlock(const int x, const int y, const int z, const int face = 1);
        bool EquipItem(const std::string& item_name);
        bool SelectHotbarSlot(const int index);
        bool Respawn();

        // ---------------- Movement inputs ----------------
        // LocalPlayer inputs are reset by the physics thread every tick,
        // so persistent states (sneak/sprint) must be re-asserted by the
        // caller on each tick (~50 ms).

        void SetInputForward(const float value);
        void SetInputLeft(const float value);
        void SetInputJump(const bool value);
        void SetInputSneak(const bool value);
        void SetInputSprint(const bool value);

        // ---------------- State ----------------

        bool HasSpawned() const;
        std::vector<double> GetPosition() const;   // {x, y, z}
        std::vector<double> GetRotation() const;   // {yaw, pitch}
        double GetHealth() const;
        int GetFood() const;
        std::string GetGameModeName() const;
        std::string GetDimension() const;
        int GetDayTime() const;

        // ---------------- World ----------------

        /// Returns {name, blockstate_id} or an empty vector if not loaded.
        std::vector<std::string> GetBlockName(const int x, const int y, const int z) const;
        bool IsBlockLoaded(const int x, const int y, const int z) const;
        std::vector<EntitySnapshot> GetEntities() const;
        std::vector<std::pair<std::string, std::string>> GetOnlinePlayers() const; // uuid, name

        // ---------------- Inventory ----------------

        /// Player inventory contents as {slot_index, item_name, count}.
        std::vector<std::vector<std::string>> GetInventoryItems() const;
        int GetSelectedHotbarSlot() const;

    protected:
        // Packet handlers -> event translation. Each calls the base
        // implementation first so Botcraft state stays consistent.

        void Handle(ProtocolCraft::ClientboundLoginPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundPlayerPositionPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundRespawnPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundSetHealthPacket& packet) override;
#if PROTOCOL_VERSION > 758 /* > 1.18.2 */
        void Handle(ProtocolCraft::ClientboundSystemChatPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundPlayerChatPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundDisguisedChatPacket& packet) override;
#endif
        void Handle(ProtocolCraft::ClientboundDisconnectPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundLoginDisconnectPacket& packet) override;
#if PROTOCOL_VERSION > 763 /* > 1.20.1 */
        void Handle(ProtocolCraft::ClientboundDisconnectConfigurationPacket& packet) override;
#endif
        void Handle(ProtocolCraft::ClientboundBlockUpdatePacket& packet) override;
        void Handle(ProtocolCraft::ClientboundSectionBlocksUpdatePacket& packet) override;
#if PROTOCOL_VERSION > 757 /* > 1.18 */
        void Handle(ProtocolCraft::ClientboundLevelChunkWithLightPacket& packet) override;
#else
        void Handle(ProtocolCraft::ClientboundLevelChunkPacket& packet) override;
#endif
        void Handle(ProtocolCraft::ClientboundAddEntityPacket& packet) override;
#if PROTOCOL_VERSION < 764 /* < 1.20.2 */
        void Handle(ProtocolCraft::ClientboundAddPlayerPacket& packet) override;
#endif
        void Handle(ProtocolCraft::ClientboundRemoveEntitiesPacket& packet) override;
#if PROTOCOL_VERSION < 769 /* < 1.21.4 */
        void Handle(ProtocolCraft::ClientboundRemoveEntityPacket& packet) override;
#endif
#if PROTOCOL_VERSION > 760 /* > 1.19.3 */
        void Handle(ProtocolCraft::ClientboundPlayerInfoUpdatePacket& packet) override;
        void Handle(ProtocolCraft::ClientboundPlayerInfoRemovePacket& packet) override;
#elif PROTOCOL_VERSION > 755 /* > 1.17 */
        void Handle(ProtocolCraft::ClientboundPlayerInfoUpdatePacket& packet) override;
#endif
        void Handle(ProtocolCraft::ClientboundContainerSetContentPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundContainerSetSlotPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundOpenScreenPacket& packet) override;
        void Handle(ProtocolCraft::ClientboundContainerClosePacket& packet) override;

    private:
        void PushEvent(const std::string& name, std::vector<EventArg> args = {});
        void UpdateKnownPlayers();
        std::string ChatToString(const ProtocolCraft::Chat& chat);

        std::deque<LeafishEvent> event_queue;
        mutable std::mutex event_mutex;

        bool spawn_emitted = false;
        std::unordered_map<std::string, std::string> known_players; // uuid -> name
        int last_health = -1;
    };
} // namespace leafish
