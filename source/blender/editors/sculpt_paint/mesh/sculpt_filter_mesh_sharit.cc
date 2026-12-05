/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsculpt
 *
 * SHARiT (plan step F6): see `sculpt_filter_mesh_sharit.hh`.
 */

#include "BLI_enumerable_thread_specific.hh"
#include "BLI_index_mask.hh"
#include "BLI_task.hh"

#include <cstdio>
#include <cstdlib>
#include <string>

#include "BKE_attribute.hh"
#include "BKE_mesh.hh"
#include "BKE_paint_bvh.hh"

#include "DNA_mesh_types.h"
#include "DNA_object_types.h"

#include "mesh_brush_common.hh"
#include "sculpt_filter.hh"
#include "sculpt_filter_mesh_sharit.hh"
#include "sculpt_intern.hh"
#include "sculpt_smooth.hh"

extern "C" bool GPU_ios_dev_switch(const char *prefix);

namespace blender::ed::sculpt_paint::filter::sharit {

namespace {

std::unique_ptr<MeshNeighbors> build(const Object &object, const IndexMask &node_mask)
{
  const bke::pbvh::Tree &pbvh = *bke::object::pbvh_get(object);
  const Mesh &mesh = *id_cast<const Mesh *>(object.data);
  const OffsetIndices<int> faces = mesh.faces();
  const Span<int> corner_verts = mesh.corner_verts();
  const GroupedSpan<int> vert_to_face_map = mesh.vert_to_face_map();
  const bke::AttributeAccessor attributes = mesh.attributes();
  const VArraySpan hide_poly = *attributes.lookup<bool>(".hide_poly", bke::AttrDomain::Face);
  const Span<bke::pbvh::MeshNode> nodes = pbvh.nodes<bke::pbvh::MeshNode>();

  auto neighbors = std::make_unique<MeshNeighbors>();
  neighbors->offsets.reinitialize(node_mask.size());
  neighbors->data.reinitialize(node_mask.size());
  node_mask.foreach_index(
      [&](const int i, const int pos) {
        calc_vert_neighbors(faces,
                            corner_verts,
                            vert_to_face_map,
                            hide_poly,
                            nodes[i].verts(),
                            neighbors->offsets[pos],
                            neighbors->data[pos]);
      },
      exec_mode::grain_size(1));
  return neighbors;
}

/** Test aid (`filter_neighbors_verify_`): the kept neighbors against ones found afresh, the
 * result appended to `Documents/run/filter_neighbors_verify.txt`. */
void verify(const Object &object, const IndexMask &node_mask, const MeshNeighbors &kept)
{
  const std::unique_ptr<MeshNeighbors> fresh = build(object, node_mask);
  int differ = 0;
  for (const int pos : IndexRange(node_mask.size())) {
    if (kept.offsets[pos].as_span() != fresh->offsets[pos].as_span() ||
        kept.data[pos].as_span() != fresh->data[pos].as_span())
    {
      differ++;
    }
  }
  const char *home = getenv("HOME");
  if (home == nullptr) {
    return;
  }
  const std::string path = std::string(home) + "/Documents/run/filter_neighbors_verify.txt";
  if (FILE *f = fopen(path.c_str(), "a")) {
    fprintf(f, "checked %d nodes, %d differ\n", int(node_mask.size()), differ);
    fclose(f);
  }
}

}  // namespace

const MeshNeighbors *mesh_neighbors(const Object &object,
                                    Cache &cache,
                                    const IndexMask &node_mask)
{
  const bke::pbvh::Tree &pbvh = *bke::object::pbvh_get(object);
  /* Only for the run's own nodes: the kept neighbors are in its node mask's order. */
  if (pbvh.type() != bke::pbvh::Type::Mesh || &node_mask != &cache.node_mask ||
      GPU_ios_dev_switch("filter_neighbors_off_"))
  {
    return nullptr;
  }
  if (!cache.sharit_neighbors || cache.sharit_neighbors->offsets.size() != node_mask.size()) {
    cache.sharit_neighbors = build(object, node_mask);
  }
  if (GPU_ios_dev_switch("filter_neighbors_verify_")) {
    verify(object, node_mask, *cache.sharit_neighbors);
  }
  return cache.sharit_neighbors.get();
}

bool smooth_translations_mesh(const Depsgraph &depsgraph,
                              const Object &object,
                              Cache &cache,
                              const MutableSpan<float3> translations)
{
  const MeshNeighbors *kept = mesh_neighbors(object, cache, cache.node_mask);
  if (kept == nullptr) {
    return false;
  }
  /* As `enhance_details.cc`'s #calc_translations_faces. */
  struct LocalData {
    Vector<float3> new_positions;
    Vector<float3> translations;
  };
  const bke::pbvh::Tree &pbvh = *bke::object::pbvh_get(object);
  const Span<float3> positions_eval = bke::pbvh::vert_positions_eval(depsgraph, object);
  const Span<bke::pbvh::MeshNode> nodes = pbvh.nodes<bke::pbvh::MeshNode>();
  threading::EnumerableThreadSpecific<LocalData> all_tls;
  cache.node_mask.foreach_index(
      [&](const int i, const int pos) {
        LocalData &tls = all_tls.local();
        const Span<int> verts = nodes[i].verts();
        const GroupedSpan<int> neighbors = kept->get(pos);

        tls.new_positions.resize(verts.size());
        const MutableSpan<float3> new_positions = tls.new_positions;
        smooth::neighbor_data_average_mesh_check_loose(
            positions_eval, verts, neighbors, new_positions);

        tls.translations.resize(verts.size());
        const MutableSpan<float3> node_translations = tls.translations;
        translations_from_new_positions(new_positions, verts, positions_eval, node_translations);
        scatter_data_mesh(node_translations.as_span(), verts, translations);
      },
      exec_mode::grain_size(1));
  return true;
}

}  // namespace blender::ed::sculpt_paint::filter::sharit
