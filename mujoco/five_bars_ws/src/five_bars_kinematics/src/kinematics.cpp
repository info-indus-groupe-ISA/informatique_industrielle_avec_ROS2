// Modèles géométriques du système 5 barres (intersection de cercles).
// Voir include/five_bars_kinematics/kinematics.hpp pour les conventions.

#include "five_bars_kinematics/kinematics.hpp"

#include <array>
#include <cmath>
#include <optional>

namespace five_bars_kinematics
{

namespace
{
using Point = std::array<double, 2>;

/// Intersection de deux cercles (centre, rayon).
/// cote = +1 : solution à gauche de c1 -> c2, cote = -1 : à droite.
std::optional<Point> intersectionCercles(
  const Point & c1, double r1, const Point & c2, double r2, double cote)
{
  const double dx = c2[0] - c1[0];
  const double dy = c2[1] - c1[1];
  const double d = std::hypot(dx, dy);                  // distance entre les centres
  if (d == 0.0 || d > r1 + r2 || d < std::abs(r1 - r2)) {
    return std::nullopt;                                // pas d'intersection
  }
  const double a = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d);  // c1 -> milieu de la corde
  const double h = std::sqrt(std::max(r1 * r1 - a * a, 0.0));  // demi-corde
  const double ux = dx / d;
  const double uy = dy / d;
  return Point{c1[0] + a * ux - cote * h * uy, c1[1] + a * uy + cote * h * ux};
}
}  // namespace

std::optional<PenPosition> forwardKinematics(const JointAngles & q, const Geometry & g)
{
  // A2 et A4 se calculent directement avec les angles moteurs
  const Point A2{g.l1 * std::cos(q.q1), g.l1 * std::sin(q.q1)};
  const Point A4{g.l0 + g.l4 * std::cos(q.q4), g.l4 * std::sin(q.q4)};
  // A3 : intersection des cercles (A2, l2) et (A4, l3), côté "haut"
  const auto A3 = intersectionCercles(A2, g.l2, A4, g.l3, +1.0);
  if (!A3) {
    return std::nullopt;
  }
  // u = direction unitaire A2 -> A3 (le stylo est lié à cette barre)
  const double ux = ((*A3)[0] - A2[0]) / g.l2;
  const double uy = ((*A3)[1] - A2[1]) / g.l2;
  // stylo = A3 + pen_dx le long de u + pen_dy à gauche de u
  return PenPosition{
    (*A3)[0] + g.pen_dx * ux - g.pen_dy * uy,
    (*A3)[1] + g.pen_dx * uy + g.pen_dy * ux};
}

std::optional<JointAngles> inverseKinematics(const PenPosition & p, const Geometry & g)
{
  // Dans le repère de la barre l2, le stylo est en (l2 + pen_dx, pen_dy) :
  // sa distance à A2 vaut r, et l'angle de décalage vaut phi.
  const double r = std::hypot(g.l2 + g.pen_dx, g.pen_dy);
  const double phi = std::atan2(g.pen_dy, g.l2 + g.pen_dx);
  // A2 : sur le cercle (A1, l1) ET à distance r du stylo
  const auto A2 = intersectionCercles({0.0, 0.0}, g.l1, {p.x, p.y}, r, +1.0);
  if (!A2) {
    return std::nullopt;
  }
  // Angle de la barre l2, puis position de A3
  const double q2 = std::atan2(p.y - (*A2)[1], p.x - (*A2)[0]) - phi;
  const Point A3{(*A2)[0] + g.l2 * std::cos(q2), (*A2)[1] + g.l2 * std::sin(q2)};
  // A4 : sur le cercle (A5, l4) ET à distance l3 de A3
  const auto A4 = intersectionCercles({g.l0, 0.0}, g.l4, A3, g.l3, -1.0);
  if (!A4) {
    return std::nullopt;
  }
  return JointAngles{
    std::atan2((*A2)[1], (*A2)[0]),
    std::atan2((*A4)[1], (*A4)[0] - g.l0)};
}

}  // namespace five_bars_kinematics