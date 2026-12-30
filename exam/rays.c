/* Ray and distance queries against a fixed triangle mesh, for the drive exam. Called from rays.py through ctypes.
 *
 * The triangles sit in a tree of boxes with eight children per node, because the compiler can then test eight boxes with one
 * vector instruction. Boxes are floats, to fit in cache, and every float is rounded so that a box can only grow: a box test may
 * let a useless triangle through but never hides a real one. Triangles are doubles and decide the answer.
 *
 * Build with -ffp-contract=off. A fused multiply-add would break the sign rule that keeps shared edges closed (see hit_triangle).
 */
#include <float.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

#define WIDTH 8          /* children per node */
#define LEAF 4           /* most triangles in one leaf */
#define BINS 16          /* candidate cuts per axis while building */
#define MAX_CUTS 40      /* after this many cuts on one branch, halve by count, so that a freak mesh cannot make a deep tree */
#define STACK 512        /* 7 waiting children per level; 40 cuts plus 31 halvings is the deepest possible branch */
#define MIN_HIT 1e-4     /* closer hits are the surface that the ray starts on */
#define FAR_AWAY 1e9     /* queries from further than this (or NaN) find nothing; keeps the float arithmetic finite */
#define BOX_SLACK (1.0f + 8.0f * FLT_EPSILON) /* covers the rounding of a few float operations */

typedef struct {
    float bound[2][3][WIDTH]; /* [low or high][axis][child]; an empty slot has low = +inf and high = -inf, so nothing enters it */
    int32_t child[WIDTH];     /* node number, or first triangle of a leaf */
    int32_t count[WIDTH];     /* triangles in the leaf, 0 for a node */
} Node;

typedef struct { double corner[3][3]; int64_t index; } Triangle; /* index is the caller's triangle number */

typedef struct { Node *nodes; Triangle *triangles; int32_t node_count; } Mesh;

typedef struct { float low[3], high[3]; int32_t triangle; } Item; /* a triangle's box while building */

typedef struct { int32_t begin, end, cuts; } Range; /* items[begin..end) and how many cuts made it */

typedef struct { float low[3], high[3]; } Box;

typedef struct { int32_t child, count; float key; } Waiting; /* key: where the box starts along the ray, or squared distance */

static const Box EMPTY = {{INFINITY, INFINITY, INFINITY}, {-INFINITY, -INFINITY, -INFINITY}};

static inline float smaller(float a, float b) { return a < b ? a : b; }
static inline float larger(float a, float b) { return a > b ? a : b; }

static inline double dot(const double *a, const double *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

static inline void subtract(const double *a, const double *b, double *out) {
    for (int k = 0; k < 3; k++) out[k] = a[k] - b[k];
}

static inline void cross(const double *a, const double *b, double *out) {
    out[0] = a[1] * b[2] - a[2] * b[1];
    out[1] = a[2] * b[0] - a[0] * b[2];
    out[2] = a[0] * b[1] - a[1] * b[0];
}

static void normal_of(const Triangle *triangle, double *out) {
    double ab[3], ac[3];
    subtract(triangle->corner[1], triangle->corner[0], ab);
    subtract(triangle->corner[2], triangle->corner[0], ac);
    cross(ab, ac, out);
}

/* ---- building ---- */

static inline void grow(Box *box, const float *low, const float *high) {
    for (int k = 0; k < 3; k++) {
        box->low[k] = smaller(box->low[k], low[k]);
        box->high[k] = larger(box->high[k], high[k]);
    }
}

static inline float half_area(const Box *box) {
    float x = box->high[0] - box->low[0], y = box->high[1] - box->low[1], z = box->high[2] - box->low[2];
    return x * y + y * z + z * x;
}

static Box box_of(const Item *items, Range range) {
    Box box = EMPTY;
    for (int32_t i = range.begin; i < range.end; i++) grow(&box, items[i].low, items[i].high);
    return box;
}

/* Twice the middle of the item's box: which side of a cut it falls on. */
static inline float middle(const Item *item, int axis) { return item->low[axis] + item->high[axis]; }

static inline int bin_of(const Item *item, int axis, float start, float scale) {
    int bin = (int)((middle(item, axis) - start) * scale);
    return bin < BINS - 1 ? bin : BINS - 1;
}

/* Cheapest place to cut these bins, by the surface area rule: a random ray enters a box in proportion to its area. */
static float best_cut(const Box *boxes, const int32_t *counts, int *cut) {
    float right_cost[BINS], best = INFINITY;
    Box box = EMPTY;
    int32_t count = 0;
    for (int b = BINS - 1; b > 0; b--) {
        grow(&box, boxes[b].low, boxes[b].high);
        count += counts[b];
        right_cost[b] = count ? half_area(&box) * (float)count : INFINITY; /* an empty side is not a cut */
    }
    box = EMPTY;
    count = 0;
    for (int b = 1; b < BINS; b++) {
        grow(&box, boxes[b - 1].low, boxes[b - 1].high);
        count += counts[b - 1];
        if (!count) continue;
        float cost = half_area(&box) * (float)count + right_cost[b];
        if (cost < best) {
            best = cost;
            *cut = b;
        }
    }
    return best;
}

/* Reorder items so that the two halves of the best cut lie next to each other. Returns where the second half starts. */
static int32_t split(Item *items, Range range) {
    int32_t halfway = range.begin + (range.end - range.begin) / 2;
    if (range.cuts >= MAX_CUTS) return halfway;
    float start[3] = {INFINITY, INFINITY, INFINITY}, stop[3] = {-INFINITY, -INFINITY, -INFINITY}, scale[3];
    for (int32_t i = range.begin; i < range.end; i++)
        for (int k = 0; k < 3; k++) {
            start[k] = smaller(start[k], middle(&items[i], k));
            stop[k] = larger(stop[k], middle(&items[i], k));
        }
    Box boxes[3][BINS];
    int32_t counts[3][BINS] = {{0}};
    for (int k = 0; k < 3; k++) {
        scale[k] = stop[k] - start[k] > 1e-9f ? BINS / (stop[k] - start[k]) : 0.0f; /* 0 puts all in one bin: no cut on this axis */
        for (int b = 0; b < BINS; b++) boxes[k][b] = EMPTY;
    }
    for (int32_t i = range.begin; i < range.end; i++)
        for (int k = 0; k < 3; k++) {
            int b = bin_of(&items[i], k, start[k], scale[k]);
            grow(&boxes[k][b], items[i].low, items[i].high);
            counts[k][b]++;
        }
    int axis = -1, cut = 0;
    float best = INFINITY;
    for (int k = 0; k < 3; k++) {
        int here = 0;
        float cost = best_cut(boxes[k], counts[k], &here);
        if (cost < best) {
            best = cost;
            axis = k;
            cut = here;
        }
    }
    if (axis < 0) return halfway; /* every triangle has the same middle */
    int32_t left = range.begin, right = range.end;
    while (left < right) {
        if (bin_of(&items[left], axis, start[axis], scale[axis]) < cut) {
            left++;
        } else {
            Item swap = items[left];
            items[left] = items[--right];
            items[right] = swap;
        }
    }
    return left;
}

/* Cut one range into up to eight, always the largest box that still needs cutting, and store them as one node. */
static int32_t build_node(Mesh *mesh, Item *items, Range whole) {
    Range ranges[WIDTH] = {whole};
    Box boxes[WIDTH] = {box_of(items, whole)};
    int used = 1;
    while (used < WIDTH) {
        int pick = -1;
        for (int i = 0; i < used; i++)
            if (ranges[i].end - ranges[i].begin > LEAF && (pick < 0 || half_area(&boxes[i]) > half_area(&boxes[pick]))) pick = i;
        if (pick < 0) break;
        Range old = ranges[pick];
        int32_t at = split(items, old);
        ranges[pick] = (Range){old.begin, at, old.cuts + 1};
        ranges[used] = (Range){at, old.end, old.cuts + 1};
        boxes[pick] = box_of(items, ranges[pick]);
        boxes[used] = box_of(items, ranges[used]);
        used++;
    }
    int32_t number = mesh->node_count++;
    Node *node = &mesh->nodes[number];
    for (int i = 0; i < WIDTH; i++) {
        const Box *box = i < used ? &boxes[i] : &EMPTY;
        for (int k = 0; k < 3; k++) {
            node->bound[0][k][i] = box->low[k];
            node->bound[1][k][i] = box->high[k];
        }
        int32_t count = i < used ? ranges[i].end - ranges[i].begin : 0;
        node->count[i] = count <= LEAF ? count : 0;
        node->child[i] = count <= LEAF ? (i < used ? ranges[i].begin : 0) : build_node(mesh, items, ranges[i]);
    }
    return number;
}

/* No usable area: a point, a line, or so thin that its normal would be rounding noise. */
static int is_degenerate(const Triangle *triangle) {
    double normal[3], longest = 0.0;
    normal_of(triangle, normal);
    for (int i = 0; i < 3; i++) {
        double edge[3];
        subtract(triangle->corner[(i + 1) % 3], triangle->corner[i], edge);
        longest = fmax(longest, dot(edge, edge));
    }
    return !(sqrt(dot(normal, normal)) > 1e-10 * longest);
}

void rays_free(Mesh *mesh) {
    if (!mesh) return;
    free(mesh->nodes);
    free(mesh->triangles);
    free(mesh);
}

/* The caller has checked that the coordinates are finite and the corner numbers in range. Returns NULL when memory runs out. */
Mesh *rays_build(const double *vertices, const int64_t *corners, int64_t triangle_count) {
    size_t room = triangle_count > 0 ? (size_t)triangle_count : 1;
    Mesh *mesh = calloc(1, sizeof *mesh);
    Item *items = malloc(room * sizeof *items);
    Triangle *source = malloc(room * sizeof *source);
    if (!mesh || !items || !source) goto fail;
    /* Every node has two children or more, so there are fewer nodes than triangles. Pages never written cost no memory. */
    mesh->nodes = aligned_alloc(64, room * sizeof(Node));
    mesh->triangles = malloc(room * sizeof(Triangle));
    if (!mesh->nodes || !mesh->triangles) goto fail;

    int32_t kept = 0;
    for (int64_t t = 0; t < triangle_count; t++) {
        Triangle *triangle = &source[kept];
        triangle->index = t;
        for (int c = 0; c < 3; c++)
            for (int k = 0; k < 3; k++) triangle->corner[c][k] = vertices[3 * corners[3 * t + c] + k];
        if (is_degenerate(triangle)) continue;
        Item *item = &items[kept];
        item->triangle = kept++;
        for (int k = 0; k < 3; k++) {
            double low = fmin(fmin(triangle->corner[0][k], triangle->corner[1][k]), triangle->corner[2][k]);
            double high = fmax(fmax(triangle->corner[0][k], triangle->corner[1][k]), triangle->corner[2][k]);
            /* The micrometre gives a flat triangle's box some thickness, so that a ray inside its plane still enters. */
            item->low[k] = nextafterf((float)(low - 1e-6), -INFINITY);
            item->high[k] = nextafterf((float)(high + 1e-6), INFINITY);
        }
    }
    build_node(mesh, items, (Range){0, kept, 0});
    for (int32_t i = 0; i < kept; i++) mesh->triangles[i] = source[items[i].triangle]; /* leaves read neighbours in memory */
    free(items);
    free(source);
    return mesh;

fail:
    free(items);
    free(source);
    rays_free(mesh);
    return NULL;
}

/* ---- queries ---- */

/* Put the children in found[] on the stack, nearest on top. */
static inline int push_sorted(Waiting *stack, int top, const Node *node, const float *key, const int *found, int count) {
    for (int i = 0; i < count; i++) {
        int c = found[i];
        Waiting entry = {node->child[c], node->count[c], key[c]};
        int at = top + i;
        while (at > top && stack[at - 1].key < entry.key) {
            stack[at] = stack[at - 1];
            at--;
        }
        stack[at] = entry;
    }
    return top + count;
}

typedef struct {
    double origin[3], shear[2], scale; /* shear and scale turn the ray into the z axis */
    int x, y, z;                       /* z is the direction's largest axis */
    float start[2][3];                 /* origin rounded [down, up] */
    float inverse[3];
    int near[3];                       /* which bound the ray meets first on each axis: 0 low, 1 high */
} Ray;

/* Returns 0 when the ray cannot hit anything: NaN, no direction, or absurdly far away. */
static int prepare(Ray *ray, const double *origin, const double *direction) {
    ray->z = 0;
    for (int k = 0; k < 3; k++) {
        if (!(fabs(origin[k]) < FAR_AWAY && fabs(direction[k]) < FAR_AWAY)) return 0;
        if (fabs(direction[k]) > fabs(direction[ray->z])) ray->z = k;
        ray->origin[k] = origin[k];
        ray->start[0][k] = nextafterf((float)origin[k], -INFINITY);
        ray->start[1][k] = nextafterf((float)origin[k], INFINITY);
        /* A very large number in place of infinity, since 0 times infinity would be NaN. */
        ray->inverse[k] = fabs(direction[k]) > 1e-30 ? (float)(1.0 / direction[k]) : (float)copysign(1e30, direction[k]);
        ray->near[k] = ray->inverse[k] < 0.0f;
    }
    if (fabs(direction[ray->z]) < 1e-6) return 0;
    ray->x = (ray->z + 1) % 3;
    ray->y = (ray->z + 2) % 3;
    ray->scale = 1.0 / direction[ray->z];
    ray->shear[0] = direction[ray->x] * ray->scale;
    ray->shear[1] = direction[ray->y] * ray->scale;
    return 1;
}

/* Watertight test (Woop, Benthin, Wald 2013). A corner moves to the same place for every triangle that uses it, and an edge
 * walked the other way gives exactly the opposite sign. So a ray on a shared edge is inside at least one neighbour.
 * Returns the distance, or -1 for a miss. */
static inline double hit_triangle(const Ray *ray, const Triangle *triangle) {
    double x[3], y[3], z[3];
    for (int c = 0; c < 3; c++) {
        const double *corner = triangle->corner[c];
        z[c] = corner[ray->z] - ray->origin[ray->z];
        x[c] = corner[ray->x] - ray->origin[ray->x] - ray->shear[0] * z[c];
        y[c] = corner[ray->y] - ray->origin[ray->y] - ray->shear[1] * z[c];
    }
    double u = x[2] * y[1] - y[2] * x[1];
    double v = x[0] * y[2] - y[0] * x[2];
    double w = x[1] * y[0] - y[1] * x[0];
    if ((u < 0.0 || v < 0.0 || w < 0.0) && (u > 0.0 || v > 0.0 || w > 0.0)) return -1.0;
    double sum = u + v + w;
    if (sum == 0.0) return -1.0; /* the ray lies in the triangle's plane */
    /* Seen edge-on, u, v and w are rounding noise and can agree by chance although the ray passes metres away. */
    if (fmin(fmin(x[0], x[1]), x[2]) > 0.0 || fmax(fmax(x[0], x[1]), x[2]) < 0.0) return -1.0;
    if (fmin(fmin(y[0], y[1]), y[2]) > 0.0 || fmax(fmax(y[0], y[1]), y[2]) < 0.0) return -1.0;
    return (u * z[0] + v * z[1] + w * z[2]) * ray->scale / sum;
}

/* Which children does the ray enter before best? Fills where it enters each, and their numbers. */
static inline int enter_children(const Node *node, const Ray *ray, float best, float *enter, int *found) {
    const float *near[3], *far[3];
    float near_start[3], far_start[3];
    for (int k = 0; k < 3; k++) {
        near[k] = node->bound[ray->near[k]][k];
        far[k] = node->bound[!ray->near[k]][k];
        near_start[k] = ray->start[!ray->near[k]][k]; /* rounded toward the box, so it enters early and leaves late */
        far_start[k] = ray->start[ray->near[k]][k];
    }
    int32_t inside[WIDTH];
    for (int c = 0; c < WIDTH; c++) {
        float in_x = (near[0][c] - near_start[0]) * ray->inverse[0], out_x = (far[0][c] - far_start[0]) * ray->inverse[0];
        float in_y = (near[1][c] - near_start[1]) * ray->inverse[1], out_y = (far[1][c] - far_start[1]) * ray->inverse[1];
        float in_z = (near[2][c] - near_start[2]) * ray->inverse[2], out_z = (far[2][c] - far_start[2]) * ray->inverse[2];
        enter[c] = larger(larger(in_x, in_y), larger(in_z, 0.0f));
        inside[c] = enter[c] <= smaller(smaller(out_x, out_y), smaller(out_z, best)) * BOX_SLACK;
    }
    int count = 0;
    for (int c = 0; c < WIDTH; c++) { /* no branch: whether a box is hit is a coin toss that the processor cannot predict */
        found[count] = c;
        count += inside[c];
    }
    return count;
}

static const Triangle *trace(const Mesh *mesh, const Ray *ray, double *distance) {
    Waiting stack[STACK];
    const Triangle *hit = NULL;
    double best = INFINITY;
    int top = 0;
    stack[top++] = (Waiting){0, 0, 0.0f};
    while (top) {
        Waiting next = stack[--top];
        if (next.key > (float)best * BOX_SLACK) continue;
        if (!next.count) {
            float enter[WIDTH];
            int found[WIDTH];
            const Node *node = &mesh->nodes[next.child];
            int count = enter_children(node, ray, (float)best, enter, found);
            top = push_sorted(stack, top, node, enter, found, count);
            continue;
        }
        for (const Triangle *t = &mesh->triangles[next.child], *end = t + next.count; t < end; t++) {
            double at = hit_triangle(ray, t);
            /* On a tie the lower number wins, so the answer does not depend on the order of the tree. */
            if (at >= MIN_HIT && (at < best || (at == best && t->index < hit->index))) {
                best = at;
                hit = t;
            }
        }
    }
    *distance = best;
    return hit;
}

void rays_cast(const Mesh *mesh, const double *origins, const double *directions, int64_t count, double *distances,
               int64_t *indices, double *cosines) {
    for (int64_t i = 0; i < count; i++) {
        const double *direction = &directions[3 * i];
        Ray ray;
        distances[i] = INFINITY;
        indices[i] = -1;
        cosines[i] = 1.0;
        if (!prepare(&ray, &origins[3 * i], direction)) continue;
        const Triangle *hit = trace(mesh, &ray, &distances[i]);
        if (!hit) continue;
        double normal[3];
        normal_of(hit, normal);
        indices[i] = hit->index;
        cosines[i] = fmin(1.0, fabs(dot(normal, direction)) / sqrt(dot(normal, normal) * dot(direction, direction)));
    }
}

/* Squared distance from a point to a triangle: straight down onto the face if it lands inside, else to the closest edge. */
static double squared_to_triangle(const double *point, const Triangle *triangle) {
    double normal[3], best = INFINITY;
    int inside = 1;
    normal_of(triangle, normal);
    for (int c = 0; c < 3; c++) {
        double edge[3], offset[3], outward[3], gap[3];
        subtract(triangle->corner[(c + 1) % 3], triangle->corner[c], edge);
        subtract(point, triangle->corner[c], offset);
        double along = fmin(1.0, fmax(0.0, dot(offset, edge) / dot(edge, edge)));
        for (int k = 0; k < 3; k++) gap[k] = offset[k] - along * edge[k];
        best = fmin(best, dot(gap, gap));
        cross(edge, normal, outward);
        if (dot(outward, offset) > 0.0) inside = 0;
    }
    if (inside) {
        double offset[3];
        subtract(point, triangle->corner[0], offset);
        double height = dot(offset, normal);
        best = fmin(best, height * height / dot(normal, normal));
    }
    return best;
}

/* Which children are closer than best? Fills a squared distance to each box, never more than the true one, and their numbers. */
static inline int near_children(const Node *node, const float down[3], const float up[3], float best, float *squared, int *found) {
    int32_t closer[WIDTH];
    for (int c = 0; c < WIDTH; c++) {
        squared[c] = 0.0f;
        for (int k = 0; k < 3; k++) {
            float gap = larger(larger(node->bound[0][k][c] - up[k], down[k] - node->bound[1][k][c]), 0.0f);
            squared[c] += gap * gap;
        }
        closer[c] = squared[c] < best * BOX_SLACK; /* strict, so that an empty slot at infinity is never entered */
    }
    int count = 0;
    for (int c = 0; c < WIDTH; c++) {
        found[count] = c;
        count += closer[c];
    }
    return count;
}

static double nearest(const Mesh *mesh, const double *point) {
    float down[3], up[3];
    for (int k = 0; k < 3; k++) {
        if (!(fabs(point[k]) < FAR_AWAY)) return INFINITY;
        down[k] = nextafterf((float)point[k], -INFINITY);
        up[k] = nextafterf((float)point[k], INFINITY);
    }
    Waiting stack[STACK];
    double best = INFINITY;
    int top = 0;
    stack[top++] = (Waiting){0, 0, 0.0f};
    while (top) {
        Waiting next = stack[--top];
        if (next.key > (float)best * BOX_SLACK) continue;
        if (!next.count) {
            float squared[WIDTH];
            int found[WIDTH];
            const Node *node = &mesh->nodes[next.child];
            int count = near_children(node, down, up, (float)best, squared, found);
            top = push_sorted(stack, top, node, squared, found, count);
            continue;
        }
        for (int32_t t = next.child; t < next.child + next.count; t++)
            best = fmin(best, squared_to_triangle(point, &mesh->triangles[t]));
    }
    return sqrt(best);
}

void rays_distance(const Mesh *mesh, const double *points, int64_t count, double *distances) {
    for (int64_t i = 0; i < count; i++) distances[i] = nearest(mesh, &points[3 * i]);
}
