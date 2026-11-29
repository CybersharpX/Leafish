#include <type_traits>
#include <variant>

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "leafish_client.hpp"

namespace py = pybind11;

namespace
{
    py::object ArgToPython(const leafish::EventArg& arg)
    {
        return std::visit([](const auto& v) -> py::object {
            using T = std::decay_t<decltype(v)>;
            if constexpr (std::is_same_v<T, std::string>)
            {
                return py::cast(v);
            }
            else if constexpr (std::is_same_v<T, bool>)
            {
                return py::bool_(v);
            }
            else
            {
                return py::cast(v);
            }
        }, arg);
    }
}

PYBIND11_MODULE(_native, m)
{
    m.doc() = "Leafish native bridge to the Botcraft Minecraft engine";

    py::class_<leafish::EntitySnapshot>(m, "EntitySnapshot")
        .def_readonly("id", &leafish::EntitySnapshot::id)
        .def_readonly("x", &leafish::EntitySnapshot::x)
        .def_readonly("y", &leafish::EntitySnapshot::y)
        .def_readonly("z", &leafish::EntitySnapshot::z)
        .def_readonly("name", &leafish::EntitySnapshot::name)
        .def_readonly("is_local_player", &leafish::EntitySnapshot::is_local_player);

    py::class_<leafish::LeafishClient>(m, "NativeClient")
        // Connection
        .def(py::init<>())
        .def("connect", &leafish::LeafishClient::Connect,
            py::arg("address"), py::arg("username") = "",
            "Connect to a server. Empty username triggers Microsoft auth.")
        .def("connect_microsoft", &leafish::LeafishClient::ConnectMicrosoft,
            py::arg("address"), py::arg("cache_key") = "")
        .def("connect_token", &leafish::LeafishClient::ConnectMinecraftToken,
            py::arg("address"), py::arg("minecraft_token"))
        .def("disconnect", &leafish::LeafishClient::Disconnect)
        .def("is_connected", &leafish::LeafishClient::IsConnected)
        .def("get_username", &leafish::LeafishClient::GetUsername)
        .def("get_connection_state", &leafish::LeafishClient::GetConnectionStateName)

        // Events
        .def("pop_events", [](leafish::LeafishClient& self, size_t max_events) {
            std::vector<py::tuple> out;
            for (const auto& ev : self.PopEvents(max_events))
            {
                py::list args;
                for (const auto& a : ev.args)
                {
                    args.append(ArgToPython(a));
                }
                out.emplace_back(py::make_tuple(py::cast(ev.name), args));
            }
            return out;
        }, py::arg("max_events") = 512)

        // Actions (blocking - call via asyncio.to_thread)
        .def("say", &leafish::LeafishClient::Say, py::arg("message"))
        .def("send_command", &leafish::LeafishClient::SendCommand, py::arg("command"))
        .def("dig", &leafish::LeafishClient::Dig,
            py::arg("x"), py::arg("y"), py::arg("z"), py::arg("timeout_ms") = 10000)
        .def("place_block", &leafish::LeafishClient::PlaceBlock,
            py::arg("item_name"), py::arg("x"), py::arg("y"), py::arg("z"),
            py::arg("timeout_ms") = 10000, py::arg("wait_confirmation") = true)
        .def("goto", &leafish::LeafishClient::GoTo,
            py::arg("x"), py::arg("y"), py::arg("z"),
            py::arg("dist_tolerance") = 1, py::arg("timeout_ms") = 30000,
            py::arg("allow_jump") = true, py::arg("sprint") = true)
        .def("look_at", &leafish::LeafishClient::LookAt,
            py::arg("x"), py::arg("y"), py::arg("z"))
        .def("interact_entity", &leafish::LeafishClient::InteractEntity, py::arg("entity_id"))
        .def("attack_entity", &leafish::LeafishClient::AttackEntity, py::arg("entity_id"))
        .def("interact_block", &leafish::LeafishClient::InteractBlock,
            py::arg("x"), py::arg("y"), py::arg("z"), py::arg("face") = 1)
        .def("equip_item", &leafish::LeafishClient::EquipItem, py::arg("item_name"))
        .def("select_hotbar_slot", &leafish::LeafishClient::SelectHotbarSlot, py::arg("index"))
        .def("respawn", &leafish::LeafishClient::Respawn)

        // Movement inputs (one-shot; inputs reset every physics tick)
        .def("set_input_forward", &leafish::LeafishClient::SetInputForward, py::arg("value"))
        .def("set_input_left", &leafish::LeafishClient::SetInputLeft, py::arg("value"))
        .def("set_input_jump", &leafish::LeafishClient::SetInputJump, py::arg("value"))
        .def("set_input_sneak", &leafish::LeafishClient::SetInputSneak, py::arg("value"))
        .def("set_input_sprint", &leafish::LeafishClient::SetInputSprint, py::arg("value"))

        // State
        .def("has_spawned", &leafish::LeafishClient::HasSpawned)
        .def("get_position", &leafish::LeafishClient::GetPosition)
        .def("get_rotation", &leafish::LeafishClient::GetRotation)
        .def("get_health", &leafish::LeafishClient::GetHealth)
        .def("get_food", &leafish::LeafishClient::GetFood)
        .def("get_game_mode", &leafish::LeafishClient::GetGameModeName)
        .def("get_dimension", &leafish::LeafishClient::GetDimension)
        .def("get_day_time", &leafish::LeafishClient::GetDayTime)

        // World
        .def("get_block_name", &leafish::LeafishClient::GetBlockName,
            py::arg("x"), py::arg("y"), py::arg("z"),
            "Returns [name, blockstate_id] or [] if not loaded")
        .def("is_block_loaded", &leafish::LeafishClient::IsBlockLoaded,
            py::arg("x"), py::arg("y"), py::arg("z"))
        .def("get_entities", &leafish::LeafishClient::GetEntities)
        .def("get_online_players", &leafish::LeafishClient::GetOnlinePlayers)

        // Inventory
        .def("get_inventory_items", &leafish::LeafishClient::GetInventoryItems,
            "Returns list of [slot_index, item_name, count, item_id]")
        .def("get_selected_hotbar_slot", &leafish::LeafishClient::GetSelectedHotbarSlot);
}
